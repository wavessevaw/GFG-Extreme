"""Deterministic independent observation scenarios, not simulated Deck power savings.

Labels describe hypotheses. The injected causes are retained for offline
evaluation only, and never supplied to ContextShadow. No hardware claims.
"""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"py_modules"))
from gfg_plugin.context_shadow import ContextShadow


def run():
    result=[]
    cases={
        "io_wait":(16,.60,25,24,5.0,"stall_candidate"),
        "cpu_bound_low_draw":(20,.65,95,25,5.0,"resource_demand"),
        "gpu_bound":(20,.65,45,98,8.9,"resource_demand"),
        "shader_compile":(15,.45,99,30,7.0,"resource_demand"),
        "fg_only":(30,.65,45,60,8.0,"fg_only"),
        "normal":(30,1.,40,55,7.0,"cap_held"),
        "ambiguous":(20,.65,70,72,5.0,"unexplained_deficit"),
    }
    for case,(real,pace,cpu,gpu,draw,expected) in cases.items():
        for onset in (5,60,181):
            for duration in (1,3,6,20):
                observer=ContextShadow()
                rows=[]
                for t in range(onset+duration+3):
                    active=onset<=t<onset+duration
                    # Independent CPU/GPU telemetry at 2 Hz? No: one sample per two seconds.
                    sensor_t=t-t%2
                    sensor_active=onset<=sensor_t<onset+duration
                    obs=observer.observe(t,42,dict(game=True,cap=30,key="app:42|90",epoch=1,
                        objective="battery",real=real if active else 30,pace=pace if active else 1.,
                        pace_required=True,draw_w=draw if active else 7.),{},
                        dict(cpu_top_core_pct=cpu if sensor_active else 40,
                             gpu_busy_pct=gpu if sensor_active else 55),
                        sensor_t,t*10**9,confirmed=True,steam_ui=False,policy_matches=True,before_tdp=9.)
                    rows.append(obs["label"])
                active_rows=rows[onset:onset+duration]
                if duration>=6:
                    assert active_rows[-1]==expected,(case,onset,duration,active_rows)
                if case!="io_wait":
                    assert "stall_candidate" not in active_rows,(case,active_rows)
                assert rows[-1]=="cap_held",(case,rows[-1])
                result.append(dict(case=case,onset=onset,duration=duration,expected=expected,
                                   labels=active_rows))
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    rows=run()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(rows,indent=2))
    print("PASS",len(rows),"independent synthetic context scenarios")
