"""Virtual display evidence regression on exact RC.2; no hardware claims."""
import json
from pathlib import Path
from sandbox.run import make_rig, play, metrics
from sandbox.vdeck import VGame, VEngine

original_step = VEngine.step
original_status = VEngine.status
def step(self):
    before = dict(self.counters)
    original_step(self)
    c = self.counters
    if not self.running:
        return
    f = self._int("kfg_multiplier") and self.app_id not in (0,769) and not self.steam_ui
    real = max(0,c["real"]-before["real"])
    gen = max(0,c["gen"]-before["gen"]) if f else 0
    repeat = max(0,self.refresh-real-gen)
    unknown = min(3,gen) if f and getattr(self,"unknown",False) else 0
    for key,value in dict(flip_real=real,flip_gen=gen-unknown,flip_repeat=repeat,
                          flip_unknown=unknown,flip_missed=0,flip_uneven=0,flip_cut=0).items():
        c[key]=c.get(key,0)+value
VEngine.step=step

def trace(rig, seconds):
    rows=[]
    for _ in range(seconds):
        play(rig,1)
        s=rig.service.snapshot
        rows.append(dict(t=rig.clock(),tdp=rig.power.tdp,real=s["live"]["real"],
                         fps=s["live"]["fps"],pace=s["live"]["pace"],
                         point=s["pilot"]["point"],phase=s["pilot"]["phase"],
                         policy=s["policy"]["state"],writes=rig.power.writes))
    return rows

def run(objective):
    rig=make_rig(VGame("display-evidence",95.0,noise=0),fg="x3",objective=objective,split=False,gpu_clock=False)
    initial=trace(rig,900)
    assert initial[-1]["phase"] in ("fixed","locked"),initial[-1]
    assert initial[-1]["pace"] is not None,initial[-1]
    tdp=rig.power.tdp
    rig.engine.unknown=True
    missing=trace(rig,120)
    assert all(r["pace"] is None for r in missing[2:]),missing[-3:]
    assert all(r["tdp"]<=tdp+.05 for r in missing), (objective,tdp,missing[-1])
    rig.engine.unknown=False
    restored=trace(rig,120)
    assert restored[-1]["pace"] is not None,restored[-1]
    assert restored[-1]["policy"]=="confirmed",restored[-1]
    rig.engine.over_budget_per_s=5
    overloaded=trace(rig,90)
    assert overloaded[-1]["tdp"] > restored[-1]["tdp"], (objective,restored[-1],overloaded[-1])
    rig.service.stop()
    assert rig.power.tdp==15 and not rig.power.owned
    return dict(initial=initial[-1],unknown=missing[-1],recovered=restored[-1],
                overloaded=overloaded[-1],restored_tdp=rig.power.tdp,
                samples=len(initial)+len(missing)+len(restored)+len(overloaded))

if __name__=="__main__":
    result={mode:run(mode) for mode in ("balanced","battery","autopilot")}
    Path("evidence").mkdir(exist_ok=True)
    Path("evidence/presentation-governor.json").write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
    print("PASS: known/unknown/recovered presentations, GPU overload and TDP restoration in three objectives")
