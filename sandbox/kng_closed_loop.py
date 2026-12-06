"""Closed-loop KNG experiment against the actual Build 18 governor.

The KNG advisor may defer a new unsolicited raise for at most two seconds
per deficit episode. It cannot change any other decisions. This is a conservative
first integration test, not the complete neural governor. The plant is synthetic.
"""
import argparse,json,sys
from pathlib import Path
from collections import Counter,deque
from statistics import fmean
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"py_modules"))
from gfg_plugin.neural_governor import Ensemble,features
from gfg_plugin.neural_mpc import Advisor,BoundedVeto
from sandbox.kng_plant import State,scenario,step
from sandbox.run import make_rig
from sandbox.vdeck import VGame

def replay(seed,mode,advisor=None):
    game,loads,cause,onset,duration=scenario(seed,180,"test")
    rig=make_rig(VGame("KNG plant",60),objective=mode)
    clock,power,g=rig.clock,rig.power,rig.service.governor
    base=clock()
    plant=State(15.,15.,48.,10,0)
    history=deque(maxlen=12)
    gate=BoundedVeto()
    counts=Counter()
    assessment=None
    eligible=False
    legacy=g._response_allow_raise
    if advisor is not None:
        def allow(now):
            if not legacy(now):
                return False
            return gate.allow(now,assessment,eligible)
        g._response_allow_raise=allow
    trace=[]
    for t,load in enumerate(loads):
        plant,obs,raw=step(game,plant,load,power.tdp)
        power.draw=raw[2]*15
        history.append(features(**obs))
        valid=obs["real"] is not None and obs["pace"] is not None
        clean=valid and obs["real"]>=.97*game.cap and obs["pace"]>=.95
        gate.update(clean)
        assessment=advisor.assess(list(history),power.tdp,game.cap,plant.age) if advisor and len(history)==12 else None
        if assessment:
            counts["assessed"]+=1
            counts["recommend_"+str(round(assessment["target"]-power.tdp,1))]+=1
            counts["no_gain"]+=int(assessment["no_gain"])
        eligible=(g.probe_from is None and not g.search_probe and mode!="quality" and
                  obs["draw"] is not None and obs["draw"]<=power.tdp-1.2 and
                  valid and obs["real"]<.93*game.cap and plant.temp<80)
        g.tick(dict(game=True,key="game",objective=mode,cap=game.cap,epoch=1,
            real=obs["real"],pace=obs["pace"],pace_required=True,temp_c=plant.temp,
            draw_w=obs["draw"],over_budget=0.,ring_miss=0.,launch_at=base,launch_app=7,
            startup_fresh=valid,response_fresh=valid))
        assert 4<=power.tdp<=15
        trace.append((power.tdp,*raw,power.writes))
        clock.t+=1
    writes=power.writes
    g.stop("test-end")
    assert not power.owned and power.tdp==15
    ups=[e for e in rig.log if e.get("kind")=="governor-tdp" and
         isinstance(e.get("was"),(float,int)) and e.get("watts",0)>e["was"]+.05]
    bad=[r[1]<.95 or r[2]<.93 for r in trace]
    maxbad=streak=0
    for b in bad:
        streak=streak+1 if b else 0
        maxbad=max(maxbad,streak)
    return dict(seed=seed,mode=mode,cause=cause,onset=onset,duration=duration,
         bad_s=sum(bad),max_bad_s=maxbad,model_wh=sum(r[3]*15+4 for r in trace)/3600,
         mean_fps=fmean(r[1]*game.cap for r in trace),writes=writes,
         raises=len(ups),veto_calls=gate.held,counts=dict(counts),
         trace=[list(r) for r in trace])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    ens=Ensemble.load(a.out/"weights.json")
    cal=json.loads((a.out/"calibration.json").read_text())
    advisor=Advisor(ens,cal["upper_gain_residual"])
    pairs=[]
    for seed in range(400000,400080):
        for mode in ("battery","autopilot"):
            before=replay(seed,mode)
            after=replay(seed,mode,advisor)
            pairs.append(dict(legacy=before,kng=after))
    summary={}
    for cause in sorted({p["legacy"]["cause"] for p in pairs}):
        rows=[p for p in pairs if p["legacy"]["cause"]==cause]
        summary[cause]=dict(n=len(rows),changed=sum(p["legacy"]["trace"]!=p["kng"]["trace"] for p in rows),
            worse=sum(p["kng"]["bad_s"]>p["legacy"]["bad_s"] for p in rows),
            better=sum(p["kng"]["bad_s"]<p["legacy"]["bad_s"] for p in rows),
            veto_calls=sum(p["kng"]["veto_calls"] for p in rows),
            delta_bad_s=fmean(p["kng"]["bad_s"]-p["legacy"]["bad_s"] for p in rows),
            delta_wh=fmean(p["kng"]["model_wh"]-p["legacy"]["model_wh"] for p in rows))
    (a.out/"closed-loop.json").write_text(json.dumps(pairs,separators=(",",":")))
    (a.out/"closed-loop-summary.json").write_text(json.dumps(summary,indent=2))
    print("KNG_CLOSED_LOOP",json.dumps(summary),flush=True)

if __name__=="__main__":
    main()
