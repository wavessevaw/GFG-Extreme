"""Paired virtual comparison of exact build revisions. No hardware claims.

Two levels: fixed known operating point, and the complete unmodified Service.
Independent stalls alter source delivery and demand separately from power.
All cases have identical seeds and event timing across source checkouts.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--repo",type=Path,required=True)
    p.add_argument("--build",type=int,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.repo.resolve()))
    for k in ("GFG_EXPERIMENTAL_HPCG","GFG_STARTUP_GUARD","GFG_RESPONSE_GUARD","GFG_RECOVERY_GUARD","GFG_CONTEXT_SHADOW"):
        os.environ.pop(k,None)
    from sandbox.run import make_rig
    from sandbox.vdeck import VGame
    rows=[]
    def up_events(log,start,end):
        return [e for e in log if start<=e["t"]<end and e.get("kind")=="governor-tdp"
                and isinstance(e.get("was"),(float,int)) and e.get("watts",0)>e["was"]+.05]
    def metrics(kind,mode,case,seed,onset,duration,trace,log,base):
        end=onset+duration
        bad=[int(cap>0 and (real<.95*cap or (pace is not None and pace<.93))) for _,_,real,cap,pace,_ in trace]
        peak=0; streak=0
        for b in bad:
            streak=streak+1 if b else 0
            peak=max(peak,streak)
        ups=up_events(log,base+onset,base+end+12)
        unsolicited=[e for e in ups if str(e.get("why","")).startswith(("fast-severe","fast-raise","window-failed"))]
        # An unsolicited upward command after full recovery is a stale raise;
        # mandatory rollbacks are reported separately, never counted as waste.
        stale=[]
        for e in unsolicited:
            k=int(round(e["t"]-base))
            if 0<=k<len(trace):
                _,_,real,cap,pace,_=trace[k]
                if cap and real>=.97*cap and (pace is None or pace>=.99):
                    stale.append(e)
        return dict(kind=kind,mode=mode,case=case,seed=seed,onset=onset,duration=duration,
            event_bad_s=sum(bad[onset:end]),post_bad_s=sum(bad[end:end+12]),
            bad_s=sum(bad),max_bad_s=peak,up_count=len(ups),unsolicited=len(unsolicited),
            stale_up=len(stale),first_up_s=None if not unsolicited else round(unsolicited[0]["t"]-base-onset,3),
            peak_tdp=max(r[0] for r in trace[onset:end+12]),
            model_wh=sum(r[1]+4 for r in trace)/3600,
            fps=statistics.fmean(r[2] for r in trace),writes=trace[-1][-1],
            trace_sha256=hashlib.sha256(json.dumps(trace,separators=(",",":")).encode()).hexdigest())
    def fixed(mode,case,onset,duration):
        rig=make_rig(VGame("fixed recovery",60),objective=mode)
        g=rig.service.governor
        expected={7:(False,False,False),11:(True,False,False),13:(True,True,False),18:(True,True,True)}[a.build]
        assert tuple(getattr(g,k,False) for k in ("startup_guard","response_guard","recovery_guard"))==expected
        clock,power=rig.clock,rig.power
        base=clock()
        g._start("game",mode)
        g.cap=30; g.epoch=1
        g._write(9,"known-good-test-point")
        g.fast=False
        g.window_start=base
        g.stable=True; g.stable_cap=30; g.stable_tdp=9
        g.search_at[30]=base+10000
        trace=[]
        for t in range(onset+duration+20):
            active=onset<=t<onset+duration
            real=30.; draw=min(8.9,power.tdp); pace=1.
            if active:
                if case=="binding_wait":
                    real=18.; draw=max(0.1,power.tdp-.1)
                elif case=="idle_wait":
                    real=18.; draw=min(5.,power.tdp)
                elif case=="recover_binding":
                    real=18.; draw=min(5.,power.tdp)
                elif case=="power_demand":
                    real=min(30.,18.+max(0.,power.tdp-9)*3.)
                    draw=max(.1,power.tdp-.1)
                elif case=="cpu_sensitive":
                    real=min(30.,18.+max(0.,power.tdp-9)*3.)
                    draw=min(6.,power.tdp)
                elif case=="pace_only":
                    pace=.65
                if case!="pace_only":
                    pace=real/30.
            if case=="recover_binding" and t==onset+duration:
                draw=max(.1,power.tdp-.1)
            power.draw=draw
            g.tick(dict(game=True,key="game",objective=mode,cap=30,epoch=1,
                        real=real,pace=pace,pace_required=True,temp_c=65,draw_w=draw,
                        over_budget=0.,ring_miss=0.,launch_at=base,launch_app=7,
                        startup_fresh=True,response_fresh=True))
            assert 4<=power.tdp<=15
            trace.append((power.tdp,draw,real,30,pace,power.writes))
            clock.t+=1
        row=metrics("fixed",mode,case,0,onset,duration,trace,rig.log,base)
        g.stop("test-end")
        assert not power.owned and power.tdp==15
        return row
    for mode in ("battery","balanced","autopilot"):
        for onset in (3,30,190):
            for duration in (2,3,5,8,20):
                for case in ("binding_wait","idle_wait","recover_binding","power_demand","cpu_sensitive","pace_only"):
                    rows.append(fixed(mode,case,onset,duration))
    def service(mode,case,seed,onset,duration,hz):
        base_game=VGame(case,60,seed=seed)
        rig=make_rig(base_game,objective=mode,refresh=hz)
        base=rig.clock()
        orig=rig.engine.step
        def step():
            t=int(rig.clock()-base)
            active=onset<=t<onset+duration
            if case=="heavy_scene":
                base_game.load=lambda _: .65 if active else 1.
            before=dict(rig.engine.counters)
            orig()
            if active and case in ("idle_wait","binding_wait","recover_binding","pace_only"):
                e=rig.engine
                if case=="pace_only":
                    if e.cap and e._int("kfg_multiplier"):
                        e.counters["gen"]=before["gen"]
                        e.counters["repeat"]=before["repeat"]+max(0.,e.refresh-e.rate)
                else:
                    rate=min(12.,e.rate)
                    e.counters["sources"]=before["sources"]+rate
                    e.counters["real"]=before["real"]+rate
                    e.counters["gen"]=before["gen"]
                    e.counters["repeat"]=before["repeat"]+max(0.,e.refresh-rate)
                    e.rate=rate
                    rig.power.draw=min(rig.power.tdp,5.) if case!="binding_wait" else max(.1,rig.power.tdp-.1)
            elif case=="recover_binding" and t==onset+duration:
                rig.power.draw=max(.1,rig.power.tdp-.1)
        rig.engine.step=step
        trace=[]
        for t in range(onset+duration+25):
            rig.engine.step(); rig.sensors.step()
            snap=rig.service.tick()
            trace.append((rig.power.tdp,rig.power.draw,rig.engine.rate,rig.engine.cap,
                          snap.get("live",{}).get("pace"),rig.power.writes))
            assert 4<=rig.power.tdp<=15
            rig.clock.t+=1
        row=metrics("service",mode,case+":"+str(hz),seed,onset,duration,trace,rig.log,base)
        rig.service.stop()
        assert not rig.power.owned and rig.power.tdp==15
        return row
    for mode in ("battery","autopilot"):
        for hz in (60,90):
            for onset in (10,100,200):
                for duration in (2,5,12):
                    for case in ("idle_wait","binding_wait","recover_binding","heavy_scene","pace_only"):
                        for seed in (17,71,123):
                            rows.append(service(mode,case,seed,onset,duration,hz))
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(rows,indent=2))
    print("BUILD",a.build,"CASES",len(rows),"FIXED",sum(r["kind"]=="fixed" for r in rows),"SERVICE",sum(r["kind"]=="service" for r in rows))

if __name__=="__main__":
    main()
