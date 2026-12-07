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
from gfg_plugin.kng_controller_reserve import ReserveController,ReserveResponseController
from gfg_plugin.kng_controller_trust import TrustRegionController,FractionalTrustController
from gfg_plugin.kng_controller_context_risk import ContextRiskController
from gfg_plugin.kng_risk import RiskEnsemble
from gfg_plugin.kng_controller_compact import CompactController
from sandbox.kng_single_risk import SingleRisk
from sandbox.kng_native_first_loop import replay
from sandbox.kng_plant import State,scenario,stress_scenario,step
from sandbox.kng_challenges import surprise
from sandbox.kng_extra_challenges import extra
from sandbox.kng_volatility_challenges import volatile
from sandbox.kng_reserve_challenges import reserve_stress
from sandbox.kng_trust_challenges import trust_stress
from sandbox.kng_predictive_challenges import predictive_stress
from sandbox.kng_energy_challenges import energy_stress
from sandbox.vdeck import VPower

def independent(seed,mode,kind,ensemble,controller=NeuralController):
    if kind=="energy":
        game,loads,family,events,contexts=energy_stress(seed)
    elif kind=="predictive":
        game,loads,family,events,contexts=predictive_stress(seed)
    elif kind=="trust":
        game,loads,family,events,contexts=trust_stress(seed)
    elif kind=="reserve":
        game,loads,family,events,contexts=reserve_stress(seed)
    elif kind=="volatility":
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


# Every arm sees precisely the same exogenous scenario and objective.
# Both modes are repeated, not independent samples of game workload.
from gfg_plugin.kng_controller_energy import arm as energy_arm
SUITES=[("normal",400000,80),("stress",500000,120),("surprise",600000,150),("extra",700000,100),
        ("stress",850000,50),("extra",860000,50),("volatility",870000,100),("reserve",880000,100),
        ("trust",890000,100),("trust",900000,60),("reserve",910000,40),("predictive",920000,100),
        ("stress",930000,40),("trust",940000,30),("reserve",950000,30),("energy",960000,150)]
def cases():
    for kind,start,n in SUITES:
        for seed in range(start,start+n):
            for mode in ("battery","autopilot"):
                yield seed,mode,kind

def compact_result(r):
    trace=r.pop("trace")
    r["frames"]=sum(x[1]*x[5] for x in trace)
    r["deficit"]=sum(max(0.,.95-x[1])+max(0.,.93-x[2]) for x in trace)
    r["energy_per_1000_frames"]=r["model_wh"]*3600000/max(1.,r["frames"])
    r["reserve_ws"]=sum(max(0.,x[0]-x[3]*15) for x in trace)
    r["actions"]=r.get("actions",[])[:25]
    r.pop("events",None)
    return r

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--shard",type=int,default=-1)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    full=RiskEnsemble.load(a.out/"risk-model.json")
    single=SingleRisk.load(a.out/"risk-model.json",a.out/"risk-single-calibration.json")
    models={"native":None,"single":single,"ensemble":full}
    if a.shard==-1:
        configs=[("legacy",None,None),("phase11",ContextRiskController,full),
                 ("phase13_native",CompactController,None),("phase13_ensemble",CompactController,full)]
    else:
        all_arms=[(f"{name}_{flags:02d}",energy_arm(flags),model)
                  for name,model in models.items() for flags in range(16)]
        configs=all_arms[a.shard*4:(a.shard+1)*4]
        assert len(configs)==4
    for name,controller,model in configs:
        rows=[]
        for seed,mode,kind in cases():
            r=replay(seed,mode,kind) if controller is None else independent(seed,mode,kind,model,controller)
            rows.append(compact_result(r))
        (a.out/f"p14-arm-{name}.json").write_text(json.dumps(rows,separators=(",",":")))
        print("P14_ARM",name,len(rows),flush=True)

if __name__=="__main__":main()
