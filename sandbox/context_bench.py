"""Compare observer-only compute cost on the CI host; not Steam Deck power."""
import argparse
import json
from pathlib import Path
import statistics
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"py_modules"))
from gfg_plugin.context_shadow import ContextShadow

def run():
    ns=[]
    records=0
    for repeat in range(5):
        o=ContextShadow()
        s=dict(game=True,cap=30,key="app:1|90",epoch=1,objective="battery",
               real=30.,pace=1.,draw_w=7.,pace_required=True)
        sensors=dict(cpu_top_core_pct=40.,gpu_busy_pct=50.)
        start=time.perf_counter_ns()
        for t in range(20000):
            s["real"]=30. if t%30<25 else 18.
            o.observe(t,1,s,{},sensors,t-t%2,t*10**9,confirmed=True,steam_ui=False,
                      policy_matches=True,before_tdp=9.)
            if t%60==0:
                o.event("governor-tdp",dict(why="fast-severe",was=9,watts=11))
            records+=len(o.drain(now=t,observed_tdp=9.))+len(o.diagnostics(t))
        ns.append((time.perf_counter_ns()-start)/20000)
    result=dict(host_median_us_per_tick=statistics.median(ns)/1000,
                host_samples_us_per_tick=[v/1000 for v in ns],records=records,
                scope="observer CPU only; no disk or Steam Deck energy")
    # A generous upper bound catches accidental heavy computation, not a performance claim.
    assert result["host_median_us_per_tick"]<1000,result
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result=run()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2))
    print("SHADOW_BENCH",result)
