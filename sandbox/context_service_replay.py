"""Full-Service fault injection with matched shadow on/off runs.

Injected source stalls are independent of the GPU capability curve. Their
labels are offline truth for this synthetic model, not hardware detection.
"""
import argparse
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sandbox.run import make_rig
from sandbox.vdeck import VGame


def replay(case,enabled,seed):
    os.environ["GFG_CONTEXT_SHADOW"]="1" if enabled else "0"
    rig=make_rig(VGame(case,60,seed=seed),objective="battery")
    trace=[]
    labels=[]
    orig=rig.engine.step
    start=rig.clock()
    sensor_at=None
    sensor_cache=None
    orig_sample=rig.sensors.sample
    def sampled():
        nonlocal sensor_at,sensor_cache
        now=rig.clock()
        if sensor_at is None or now-sensor_at>=2:
            sensor_cache=orig_sample()
            sensor_at=now
            rig.sensors.sampled_at=now
            active=100<=now-start<108
            if active and case in ("io_wait","cpu_wait","compile"):
                sensor_cache["cpu_top_core_pct"]=95 if case=="compile" else 25
                sensor_cache["gpu_busy_pct"]=25
        return sensor_cache
    rig.sensors.sample=sampled
    def step():
        t=int(rig.clock()-start)
        # Model an independent wait: stop new sources, but not the display.
        if case in ("io_wait","cpu_wait","compile") and 100<=t<108:
            before=dict(rig.engine.counters)
            orig()
            c=rig.engine.counters
            rate=8.
            c["sources"]=before["sources"]+rate
            c["real"]=before["real"]+rate
            c["gen"]=before["gen"]
            c["repeat"]=before["repeat"]+rig.engine.refresh-rate
            rig.engine.rate=rate
            rig.power.draw=min(rig.power.tdp,5. if case!="compile" else 8.)
        else:
            orig()
    rig.engine.step=step
    for t in range(160):
        if case=="ui" and t in (100,108):
            rig.engine.steam_ui=t==100
        if case=="refresh" and t==100:
            rig.engine.refresh=60
        rig.engine.step()
        rig.sensors.step()
        snap=rig.service.tick()
        gov=snap.get("governor",{})
        trace.append((rig.power.tdp,rig.power.writes,rig.engine.cap,rig.engine.rate,
                      rig.engine.sends,gov.get("stable"),gov.get("probing"),gov.get("owned")))
        labels.append(snap.get("context_shadow",{}).get("label"))
        rig.clock.t+=1
    rig.service.stop()
    assert not rig.power.owned and rig.power.tdp==15
    events=[e for e in rig.log if e["src"]!="context-shadow"]
    return trace,events,labels


def run():
    old=os.environ.get("GFG_CONTEXT_SHADOW")
    rows=[]
    try:
        for case in ("io_wait","cpu_wait","compile","ui","refresh","steady"):
            for seed in range(5):
                a,ae,_=replay(case,False,seed)
                b,be,labels=replay(case,True,seed)
                assert a==b and ae==be,(case,seed)
                if case=="compile":
                    assert "stall_candidate" not in labels[100:108],(case,seed,labels[100:108])
                rows.append(dict(case=case,seed=seed,labels=labels[95:115],identical=True))
    finally:
        if old is None:
            os.environ.pop("GFG_CONTEXT_SHADOW",None)
        else:
            os.environ["GFG_CONTEXT_SHADOW"]=old
    return rows

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    rows=run()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(rows,indent=2))
    print("PASS",len(rows),"full Service shadow-on/off fault pairs with exact journal and TDP identity")
