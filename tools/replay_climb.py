"""Reproduce the 90 Hz Lite recovery regression across identical load changes.
Run in either checkout with PYTHONPATH=.:py_modules python3 /path/to/replay_climb.py
"""
from statistics import mean

from tools.flux_replay import virtual_kms, make_rig, VGame


def replay(seed):
    game=VGame("flux",55,load=lambda t:31/55 if 1180<=t<1360 else 1.,noise=.008,seed=seed)
    rig=make_rig(game,objective="autopilot",split=False,gpu_clock=False,refresh=90,battery=80.)
    virtual_kms(rig)
    points={}
    rows=[]
    for step in range(1560):
        rig.engine.step()
        rig.sensors.step()
        state=rig.service.tick()
        pilot=state["pilot"]
        if step >= 360:
            if pilot["phase"]=="locked" and pilot["point"]==rig.engine.cap:
                points.setdefault(pilot["point"], step-360)
            rows.append((rig.engine.rate, rig.power.draw))
        rig.clock.t+=1
    rig.service.stop()
    assert rig.power.tdp==rig.power.user_tdp
    return (*(points.get(p,"-") for p in (35,40,45)),
            *(round(mean(col),3) for col in zip(*rows[-60:])))


if __name__=="__main__":
    print("seed,locked35_s,locked40_s,locked45_s,final_minute_native,final_minute_model_w")
    for seed in range(1,6):
        print(seed,*replay(seed),sep=",")
