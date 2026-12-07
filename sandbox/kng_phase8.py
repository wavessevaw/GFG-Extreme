"""Independent control experiment against unchanged Build 18 in synthetic plants.
Uses the actual virtual actuator; production Service and hardware untouched.
"""
import argparse,json,sys
from pathlib import Path
from statistics import fmean
from dataclasses import replace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"py_modules"))
from gfg_plugin.kng_factorized import FactorizedEnsemble
from gfg_plugin.kng_controller import NeuralController
from gfg_plugin.kng_controller_adaptive import AdaptiveController
from gfg_plugin.kng_controller_volatility import VolatilityController
from gfg_plugin.kng_effects import EffectEnsemble
from sandbox.kng_native_first_loop import replay
from sandbox.kng_plant import State,scenario,stress_scenario,step
from sandbox.kng_challenges import surprise
from sandbox.kng_extra_challenges import extra
from sandbox.kng_volatility_challenges import volatile
from sandbox.vdeck import VPower

def independent(seed,mode,kind,ensemble,controller=NeuralController):
    if kind=="volatility":
        game,loads,family,events,contexts=volatile(seed)
    elif kind=="extra":
        game,loads,family,events,contexts=extra(seed)
    elif kind=="surprise":
        game,loads,family,events,contexts=surprise(seed)
    elif kind=="stress":
        game,loads,family,events=stress_scenario(seed,240,"test");contexts={}
    else:
        game,loads,family,onset,duration=scenario(seed,180,"test")
        events=[(onset,onset+duration,family)];contexts={}
    ctl=controller(ensemble,mode)
    power=VPower(user_tdp=15,minimum=4)
    power.claim()
    plant=State(15.,15.,48.,10,0)
    active=mode;ac=False;epoch=1;hold_until=-1
    thermal_ceiling=15.;cool=0;last_thermal=-100
    trace=[];actions=[];alias=None
    for t,load in enumerate(loads):
        if t in contexts:
            cap,mult,override,next_ac,hold=contexts[t]
            game=replace(game,cap=cap,mult=mult)
            active=override or mode
            if ac!=next_ac:
                ac=next_ac
                power.steamos_power_source()
                power.verify_ownership()
                if not power.owned:power.claim()
            epoch+=1;hold_until=t+hold
        plant,obs,raw=step(game,plant,load,power.tdp)
        power.draw=raw[2]*15
        if family=="sensor_alias" and any(a<=t<b and k=="sensor_alias" for a,b,k in events):
            if alias is None:alias=(obs["cpu"],obs["gpu"])
            obs["cpu"],obs["gpu"]=alias
        else:alias=None
        # Independent virtual safety wrapper, not claimed equivalent to
        # production ownership/thermal transactions.
        if plant.temp>=97:thermal_ceiling=4.;cool=0
        elif plant.temp>=85 and t-last_thermal>=8:
            thermal_ceiling=max(4.,min(thermal_ceiling,power.tdp)-1);last_thermal=t;cool=0
        elif plant.temp<75:
            cool+=1
            if cool>=30:thermal_ceiling=15.
        else:cool=0
        hi=min(15.,power.initial or 15.,thermal_ceiling)
        if plant.temp>=80:hi=min(hi,power.tdp)
        ctx=(epoch,game.cap,game.mult,active,ac)
        if not power.verify_ownership()["owned"]:raise AssertionError("lost ownership")
        old=power.tdp
        target,reason=ctl.decide(t,ctx,obs,4.,hi,t<hold_until)
        assert 4.-1e-6<=target<=hi+1e-6,(seed,t,target,hi,reason)
        if abs(target-old)>.05:
            result=power.set_tdp_w(target)
            assert result["success"]
            ctl.applied(t,old,power.tdp,reason,obs)
            actions.append((t,old,power.tdp,reason))
        trace.append((power.tdp,*raw,power.writes,game.cap))
    writes=power.writes
    power.restore_if_owned()
    assert not power.owned and power.tdp==15
    bad=[r[1]<.95 or r[2]<.93 for r in trace]
    worst=streak=0
    for v in bad:
        streak=streak+1 if v else 0;worst=max(worst,streak)
    light_ids={i for a,b,k in events if k=="light" for i in range(a,min(b,len(trace)))}
    return dict(seed=seed,mode=mode,kind=kind,cause=family,events=events,
        bad_s=sum(bad),max_bad_s=worst,model_wh=sum(r[3]*15+4 for r in trace)/3600,
        fps=fmean(r[1]*r[5] for r in trace),writes=writes,
        light_tdp_ws=sum(trace[i][0] for i in light_ids),light_s=len(light_ids),
        actions=actions,counts=dict(ctl.counts),trace=[list(r) for r in trace])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    ensemble=FactorizedEnsemble.load(a.out/"factorized.json")
    effect_ensemble=EffectEnsemble.load(a.out/"factorized.json")
    pairs=[]
    # Prior 900 trajectories are a development regression set, not untouched
    # validation. A disjoint set of seeds adds a fresh synthetic holdout.
    suites=[("normal",400000,80),("stress",500000,120),("surprise",600000,150),("extra",700000,100),
            ("stress",850000,50),("extra",860000,50),("volatility",870000,100)]
    for kind,start,n in suites:
        for seed in range(start,start+n):
            for mode in ("battery","autopilot"):
                old=replay(seed,mode,kind)
                p7=independent(seed,mode,kind,ensemble,AdaptiveController)
                p8=independent(seed,mode,kind,effect_ensemble,VolatilityController)
                no_nn=independent(seed,mode,kind,None,VolatilityController)
                pairs.append(dict(legacy=old,phase7=p7,phase8=p8,ablation=no_nn))
        print("P8_FINISHED",kind,start,n*2,flush=True)
    summary={}
    for partition in ("development","fresh"):
        subset=[p for p in pairs if (p["legacy"]["seed"]>=870000)==(partition=="fresh")]
        summary[partition]={}
        for arm,base in (("phase8","legacy"),("phase8","phase7"),("phase8","ablation")):
            key=arm+"_vs_"+base
            out={}
            for cause in ["ALL"]+sorted({p["legacy"]["cause"] for p in subset}):
                q=[p for p in subset if cause=="ALL" or p["legacy"]["cause"]==cause]
                out[cause]=dict(n=len(q),worse=sum(p[arm]["bad_s"]>p[base]["bad_s"] for p in q),
                    better=sum(p[arm]["bad_s"]<p[base]["bad_s"] for p in q),
                    delta_bad=fmean(p[arm]["bad_s"]-p[base]["bad_s"] for p in q),
                    delta_max_bad=fmean(p[arm]["max_bad_s"]-p[base]["max_bad_s"] for p in q),
                    delta_wh=fmean(p[arm]["model_wh"]-p[base]["model_wh"] for p in q),
                    delta_light_ws=fmean(p[arm]["light_tdp_ws"]-p[base]["light_tdp_ws"] for p in q),
                    delta_writes=fmean(p[arm]["writes"]-p[base]["writes"] for p in q))
            summary[partition][key]=out
        print("P8_SUMMARY",partition,json.dumps(summary[partition]),flush=True)
    worst=sorted(pairs,key=lambda p:p["phase8"]["bad_s"]-p["phase7"]["bad_s"],reverse=True)[:5]
    print("P8_WORST",json.dumps([dict(seed=p["legacy"]["seed"],mode=p["legacy"]["mode"],cause=p["legacy"]["cause"],
        before=p["phase7"]["bad_s"],after=p["phase8"]["bad_s"],actions=p["phase8"]["actions"][:20]) for p in worst]),flush=True)
    (a.out/"adaptive-p8-summary.json").write_text(json.dumps(summary,indent=2))
    (a.out/"adaptive-p8-traces.json").write_text(json.dumps(pairs,separators=(",",":")))

if __name__=="__main__":
    main()
