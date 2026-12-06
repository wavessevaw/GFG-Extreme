"""KNG Phase 4: actual Build 18 governor plus isolated research interventions.
Compare fixed seeds, original/stress and unseen challenge families. No hardware
or production integration. The neural policy cannot write directly.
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
from sandbox.run import make_rig
from sandbox.vdeck import VGame

def replay(seed,mode,kind,advisor=None):
    if kind=="surprise":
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
    gate=BoundedVeto()
    counts=Counter()
    assessment=None
    eligible=False
    t=0
    active_mode=mode
    ac=False
    epoch=1
    hold_until=-1
    context=(epoch,game.cap,game.mult,active_mode,ac)
    legacy_allow=g._response_allow_raise
    legacy_raise=g._response_write_raise
    legacy_finish=g._finish_search
    legacy_search=g._maybe_search
    last_accel=-1e9
    if advisor:
        def allow(now):
            if not legacy_allow(now):
                return False
            verdict=assessment
            if verdict and memory.transient(verdict,list(history)):
                verdict={**verdict,"no_gain":True}
            return gate.allow(now,verdict,eligible)
        def raise_power(now,target,reason):
            before=g.tdp
            ok=legacy_raise(now,target,reason)
            if ok and before is not None and g.tdp is not None:
                memory.on_raise(t,before,g.tdp,assessment)
            return ok
        def finish(now,success):
            research=g.search_probe and getattr(g,"_kng_research_probe",False)
            ok=legacy_finish(now,success)
            if research and ok:
                g._kng_research_probe=False
                counts["release_accept" if success else "release_reject"]+=1
                if not success:memory.on_rollback()
            return ok
        def search(now,draw,verdict=None):
            nonlocal last_accel
            due=g.search_at.get(g.cap,now+8)
            if (g.stable and g.objective in ("battery","autopilot") and
                g.probe_from is None and not g.warm and g.thermal_ceiling is None and
                g.tdp is not None and g.search_failures.get(g.cap,0)==0 and
                g._floor(g.cap)<g.tdp-1+.05 and verdict and g._search_healthy(verdict) and
                now-last_accel>=8 and now<due and memory.cal.can_release(assessment,list(history))):
                g.search_at[g.cap]=now
                last_accel=now
                counts["accelerated_normal_search"]+=1
            legacy_search(now,draw,verdict)
        g._response_allow_raise=allow
        g._response_write_raise=raise_power
        g._finish_search=finish
        g._maybe_search=search

    def try_release(now):
        # This research adapter uses the existing verified actuator and the
        # exact periodic search rollback transaction. No safety path is vetoed.
        if not advisor or not memory.can_release(t,power.tdp,assessment):
            return
        if (not g.owned or g.paused or g.hold or g.restore_pending or
            g.acquisition_restore is not None or g.search_probe or g.probe_from is not None or
            g.objective not in ("battery","autopilot") or g.cap!=game.cap or
            g.tdp is None or abs(g.tdp-power.tdp)>.05 or g.changed_at>=now or
            g.warm or g.thermal_ceiling is not None or plant.temp>=80):
            return
        if g.search_at.get(g.cap,now)>now or g._verified().get("external_change"):
            return
        low=g._limits()["low"] or 4.
        target=g.tdp-1.
        if target<max(low,g._floor(g.cap))-.05:
            return
        previous=g.tdp
        memory.mark_release(t)
        if g._write(target,"kng-lease-release"):
            if g.tdp>=previous-.45:
                memory.on_rollback()
                return
            g.search_probe=True
            g.search_restore_pending=False
            g.probe_from=previous
            g.probe_bad=0
            g.recent.clear()
            g.window_start=now
            g._kng_research_probe=True
            counts["lease_release"]+=1
        elif g.owned:
            g.search_probe=True
            g.search_restore_pending=True
            g.probe_from=previous
            g._kng_research_probe=True
            g._finish_search(now,False)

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
            gate=BoundedVeto()
        plant,obs,raw=step(game,plant,load,power.tdp)
        power.draw=raw[2]*15
        if family=="sensor_alias" and any(a<=t<b and k=="sensor_alias" for a,b,k in events):
            if alias is None:alias=(obs["cpu"],obs["gpu"])
            obs["cpu"],obs["gpu"]=alias
        else:alias=None
        history.append(features(**obs))
        valid=obs["real"] is not None and obs["pace"] is not None
        clean=valid and obs["real"]>=.97*game.cap and obs["pace"]>=.95
        gate.update(clean)
        assessment=advisor.assess(list(history),power.tdp,game.cap,plant.age) if advisor and len(history)==12 else None
        memory.observe(t,context,power.tdp,obs,assessment)
        eligible=(g.probe_from is None and not g.search_probe and active_mode!="quality" and
                  obs["draw"] is not None and obs["draw"]<=power.tdp-1.8 and
                  valid and obs["real"]<.93*game.cap and plant.temp<80 and t>=hold_until)
        g.tick(dict(game=True,key="game",objective=active_mode,cap=game.cap,epoch=epoch,
            hold_ceiling=t<hold_until,ac=ac,real=obs["real"],pace=obs["pace"],pace_required=True,
            temp_c=plant.temp,draw_w=obs["draw"],over_budget=0.,ring_miss=0.,
            launch_at=base,launch_app=7,startup_fresh=valid,response_fresh=valid))
        try_release(clock())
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
    # Evaluate actual excess-power residence in exogenous light intervals
    # relative to the same-build initial light point, not just mean TDP.
    initial=min((r[0] for r in trace[55:85] if r[1]>=.97 and r[2]>=.99),default=15.)
    light=[r for start,end,k in events if k=="light" for r in trace[start:end]]
    excess=sum(max(0.,r[0]-initial) for r in light)
    return dict(seed=seed,mode=mode,kind=kind,cause=family,events=events,
        bad_s=sum(bad),max_bad_s=maxbad,model_wh=sum(r[3]*15+4 for r in trace)/3600,
        fps=fmean(r[1]*r[5] for r in trace),writes=writes,
        light_excess_ws=excess,light_s=len(light),counts=dict(counts),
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
    for kind,start,n in (("normal",400000,80),("stress",500000,120),("surprise",600000,150)):
        for seed in range(start,start+n):
            for mode in ("battery","autopilot"):
                before=replay(seed,mode,kind)
                after=replay(seed,mode,kind,advisor)
                pairs.append(dict(legacy=before,kng=after))
        print("ADAPTIVE_FINISHED",kind,n*2,flush=True)
    summary={}
    for cause in sorted({p["legacy"]["cause"] for p in pairs}):
        rows=[p for p in pairs if p["legacy"]["cause"]==cause]
        summary[cause]=dict(n=len(rows),changed=sum(p["legacy"]["trace"]!=p["kng"]["trace"] for p in rows),
            worse=sum(p["kng"]["bad_s"]>p["legacy"]["bad_s"] for p in rows),
            better=sum(p["kng"]["bad_s"]<p["legacy"]["bad_s"] for p in rows),
            release=sum(p["kng"]["counts"].get("lease_release",0) for p in rows),
            accept=sum(p["kng"]["counts"].get("release_accept",0) for p in rows),
            reject=sum(p["kng"]["counts"].get("release_reject",0) for p in rows),
            delta_bad_s=fmean(p["kng"]["bad_s"]-p["legacy"]["bad_s"] for p in rows),
            delta_light_ws=fmean(p["kng"]["light_excess_ws"]-p["legacy"]["light_excess_ws"] for p in rows),
            delta_wh=fmean(p["kng"]["model_wh"]-p["legacy"]["model_wh"] for p in rows),
            delta_writes=fmean(p["kng"]["writes"]-p["legacy"]["writes"] for p in rows))
    (a.out/"adaptive-loop.json").write_text(json.dumps(pairs,separators=(",",":")))
    (a.out/"adaptive-summary.json").write_text(json.dumps(summary,indent=2))
    print("ADAPTIVE_SUMMARY",json.dumps(summary),flush=True)
    worst=sorted(pairs,key=lambda p:p["kng"]["bad_s"]-p["legacy"]["bad_s"],reverse=True)[:5]
    print("ADAPTIVE_WORST",json.dumps([dict(seed=p["legacy"]["seed"],mode=p["legacy"]["mode"],cause=p["legacy"]["cause"],
        before=p["legacy"]["bad_s"],after=p["kng"]["bad_s"],counts=p["kng"]["counts"]) for p in worst]),flush=True)
    # Print a real trajectory only when an accelerated release was attempted.
    changed=[p for p in pairs if p["kng"]["counts"].get("lease_release",0)]
    if changed:
        q=next((p for p in changed if p["legacy"]["cause"]=="lease_return"),changed[0])
        print("ADAPTIVE_TRACE",json.dumps(dict(seed=q["legacy"]["seed"],mode=q["legacy"]["mode"],cause=q["legacy"]["cause"],
             events=q["legacy"]["events"],legacy=[round(r[0],1) for r in q["legacy"]["trace"]],
             kng=[round(r[0],1) for r in q["kng"]["trace"]],counts=q["kng"]["counts"])),flush=True)

if __name__=="__main__":
    main()
