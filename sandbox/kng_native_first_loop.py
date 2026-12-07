"""Phase 5: native-first recovery, stable-search scheduling only.
No experimental direct writes and no veto of a legacy upward action.
Evaluate strict and context-rehabilitation arms against exact Build 18.
"""
import argparse,json,sys
from pathlib import Path
from collections import Counter,deque
from dataclasses import replace
from statistics import fmean
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"py_modules"))
from gfg_plugin.neural_governor import features
from gfg_plugin.kng_factorized import FactorizedEnsemble
from gfg_plugin.neural_mpc import Advisor,BoundedVeto
from gfg_plugin.kng_adaptive import RegimeMemory
from sandbox.kng_plant import State,scenario,stress_scenario,step
from sandbox.kng_challenges import surprise
from sandbox.kng_native_first import ReleaseScheduler
from sandbox.kng_extra_challenges import extra
from sandbox.kng_volatility_challenges import volatile
from sandbox.kng_reserve_challenges import reserve_stress
from sandbox.kng_trust_challenges import trust_stress
from sandbox.kng_predictive_challenges import predictive_stress
from sandbox.kng_energy_challenges import energy_stress
from sandbox.run import make_rig
from sandbox.vdeck import VGame

def replay(seed,mode,kind,advisor=None,policy="strict"):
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
        game,loads,family,events=stress_scenario(seed,240,"test")
        contexts={}
    else:
        game,loads,family,onset,duration=scenario(seed,180,"test")
        events=[(onset,onset+duration,family)]
        contexts={}
    rig=make_rig(VGame("KNG adaptive",60),objective=mode)
    clock,power,g=rig.clock,rig.power,rig.service.governor
    base=clock()
    plant=State(15.,15.,48.,10,0)
    memory=RegimeMemory()
    history=deque(maxlen=12)
    scheduler=ReleaseScheduler(policy)
    counts=Counter()
    assessment=None
    eligible=False
    t=0
    active_mode=mode
    ac=False
    epoch=1
    hold_until=-1
    context=(epoch,game.cap,game.mult,active_mode,ac)
    legacy_raise=g._response_write_raise
    legacy_finish=g._finish_search
    legacy_search=g._maybe_search
    if advisor:
        def raise_power(now,target,reason):
            before=g.tdp
            ok=legacy_raise(now,target,reason)
            if ok and before is not None and g.tdp is not None:
                memory.on_raise(t,before,g.tdp,assessment)
            return ok
        def finish(now,success):
            research=g.search_probe and scheduler.pending
            ok=legacy_finish(now,success)
            if research and ok:
                scheduler.pending=False
                counts["release_accept" if success else "release_reject"]+=1
                if not success:memory.on_rollback()
            return ok
        def search(now,draw,verdict=None):
            # This callback is reachable only after the actual governor has
            # chosen its stable/periodic-search path. No competing write.
            accelerated=scheduler.advance(g,now,t,memory,assessment,verdict,plant.temp)
            before=g.search_probe
            legacy_search(now,draw,verdict)
            if accelerated:
                if not before and g.search_probe:
                    scheduler.pending=True
                    memory.mark_release(t)
                    counts["release_accelerated"]+=1
                else:
                    counts["release_noop"]+=1
        g._response_write_raise=raise_power
        g._finish_search=finish
        g._maybe_search=search

    trace=[]
    decisions=[]
    alias=None
    for t,load in enumerate(loads):
        if t in contexts:
            cap,mult,override,next_ac,hold=contexts[t]
            game=replace(game,cap=cap,mult=mult)
            active_mode=override or mode
            if ac!=next_ac:
                ac=next_ac
                power.steamos_power_source()
            epoch+=1
            hold_until=t+hold
            context=(epoch,game.cap,game.mult,active_mode,ac)
            memory.reset(context)
            history.clear()
            scheduler=ReleaseScheduler(policy)
        plant,obs,raw=step(game,plant,load,power.tdp)
        power.draw=raw[2]*15
        if family=="sensor_alias" and any(a<=t<b and k=="sensor_alias" for a,b,k in events):
            if alias is None:alias=(obs["cpu"],obs["gpu"])
            obs["cpu"],obs["gpu"]=alias
        else:alias=None
        history.append(features(**obs))
        valid=obs["real"] is not None and obs["pace"] is not None
        clean=valid and obs["real"]>=.97*game.cap and obs["pace"]>=.95
        assessment=advisor.assess(list(history),power.tdp,game.cap,plant.age) if advisor and len(history)==12 else None
        memory.observe(t,context,power.tdp,obs,assessment)
        eligible=(g.probe_from is None and not g.search_probe and active_mode!="quality" and
                  obs["draw"] is not None and obs["draw"]<=power.tdp-1.8 and
                  valid and obs["real"]<.93*game.cap and plant.temp<80 and t>=hold_until)
        g.tick(dict(game=True,key="game",objective=active_mode,cap=game.cap,epoch=epoch,
            hold_ceiling=t<hold_until,ac=ac,real=obs["real"],pace=obs["pace"],pace_required=True,
            temp_c=plant.temp,draw_w=obs["draw"],over_budget=0.,ring_miss=0.,
            launch_at=base,launch_app=7,startup_fresh=valid,response_fresh=valid))
        if not g.search_probe:
            scheduler.pending=False
        assert 4<=power.tdp<=15
        trace.append((power.tdp,*raw,power.writes,game.cap))
        clock.t+=1
    writes=power.writes
    g.stop("test-end")
    assert not power.owned and power.tdp==15
    bad=[r[1]<.95 or r[2]<.93 for r in trace]
    maxbad=streak=0
    for b in bad:
        streak=streak+1 if b else 0
        maxbad=max(maxbad,streak)
    # Absolute TDP residence over the same exogenous light timestamps.
    # No per-build reference subtraction or double-counted overlaps.
    light_ids={i for start,end,k in events if k=="light" for i in range(start,min(end,len(trace)))}
    light=[trace[i] for i in sorted(light_ids)]
    excess=sum(r[0] for r in light)
    return dict(seed=seed,mode=mode,kind=kind,cause=family,events=events,policy=policy,
        bad_s=sum(bad),max_bad_s=maxbad,model_wh=sum(r[3]*15+4 for r in trace)/3600,
        fps=fmean(r[1]*r[5] for r in trace),writes=writes,
        light_tdp_ws=excess,light_s=len(light),counts=dict(counts),
        regime_changes=memory.changes,action_calibration=memory.action_count,
        trace=[list(r) for r in trace])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    ens=FactorizedEnsemble.load(a.out/"factorized.json")
    cal=json.loads((a.out/"factorized-calibration.json").read_text())
    advisor=Advisor(ens,cal["upper_gain_residual"])
    pairs=[]
    for kind,start,n in (("normal",400000,80),("stress",500000,120),("surprise",600000,150),("extra",700000,100)):
        for seed in range(start,start+n):
            for mode in ("battery","autopilot"):
                before=replay(seed,mode,kind)
                strict=replay(seed,mode,kind,advisor,"strict")
                rehab=replay(seed,mode,kind,advisor,"rehab")
                pairs.append(dict(legacy=before,strict=strict,rehab=rehab))
        print("NATIVE_FIRST_FINISHED",kind,n*2,flush=True)
    summary={}
    for arm in ("strict","rehab"):
        arm_summary={}
        for cause in sorted({p["legacy"]["cause"] for p in pairs}):
            rows=[p for p in pairs if p["legacy"]["cause"]==cause]
            arm_summary[cause]=dict(n=len(rows),changed=sum(p["legacy"]["trace"]!=p[arm]["trace"] for p in rows),
                worse=sum(p[arm]["bad_s"]>p["legacy"]["bad_s"] for p in rows),
                better=sum(p[arm]["bad_s"]<p["legacy"]["bad_s"] for p in rows),
                release=sum(p[arm]["counts"].get("release_accelerated",0) for p in rows),
                accept=sum(p[arm]["counts"].get("release_accept",0) for p in rows),
                reject=sum(p[arm]["counts"].get("release_reject",0) for p in rows),
                delta_bad_s=fmean(p[arm]["bad_s"]-p["legacy"]["bad_s"] for p in rows),
                delta_light_ws=fmean(p[arm]["light_tdp_ws"]-p["legacy"]["light_tdp_ws"] for p in rows),
                delta_wh=fmean(p[arm]["model_wh"]-p["legacy"]["model_wh"] for p in rows),
                delta_writes=fmean(p[arm]["writes"]-p["legacy"]["writes"] for p in rows))
        summary[arm]=arm_summary
        worst=sorted(pairs,key=lambda p:p[arm]["bad_s"]-p["legacy"]["bad_s"],reverse=True)[:5]
        print("NATIVE_FIRST_WORST",arm,json.dumps([dict(seed=p["legacy"]["seed"],mode=p["legacy"]["mode"],cause=p["legacy"]["cause"],
              before=p["legacy"]["bad_s"],after=p[arm]["bad_s"],counts=p[arm]["counts"]) for p in worst]),flush=True)
    # Compare both arms against the same legacy trace, never a self-normalized baseline.
    (a.out/"native-first-traces.json").write_text(json.dumps(pairs,separators=(",",":")))
    (a.out/"native-first-summary.json").write_text(json.dumps(summary,indent=2))
    print("NATIVE_FIRST_SUMMARY",json.dumps(summary),flush=True)

if __name__=="__main__":
    main()
