"""Actual paired full-Service simulation (model results, not Deck measurements).

Run against the same source revision with --experimental 0/1 and against the
exact released baseline with --repo. Every run includes a deterministic trace
hash; compare default-off hashes to the released source.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument("--experimental",choices=("0","1","default"),default="default")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--seeds",type=int,default=20)
    a=parser.parse_args()
    sys.path.insert(0,str(a.repo.resolve()))
    if a.experimental=="default":
        os.environ.pop("GFG_EXPERIMENTAL_HPCG",None)
    else:
        os.environ["GFG_EXPERIMENTAL_HPCG"]=a.experimental
    from sandbox.run import make_rig
    from sandbox.vdeck import VGame, VPower

    class QuantizedPower(VPower):
        def set_tdp_w(self,w):
            return super().set_tdp_w(round(w))

    class SharedCPU(VGame):
        def __init__(self,*args,cpu_base=200.,cpu_slope=0.,**kw):
            super().__init__(*args,cpu_fps=cpu_base,**kw)
            self.cpu_base=cpu_base; self.cpu_slope=cpu_slope
        def capability(self,tdp,t,generating):
            self.cpu_fps=self.cpu_base+self.cpu_slope*max(0.,tdp-4.)
            return super().capability(tdp,t,generating)

    cases=[
        ("steady", "autopilot",90,60.,lambda t:1.,None,200.,0.),
        ("balanced", "balanced",90,52.,lambda t:1.,None,200.,0.),
        ("light_to_heavy", "battery",90,55.,lambda t:1.2 if t<100 else .73,None,200.,0.),
        ("heavy_to_light", "autopilot",90,53.,lambda t:.76 if t<100 else 1.4,None,200.,0.),
        ("cyclic", "autopilot",90,52.,lambda t:1.20 if int(t//25)%2==0 else .78,None,200.,0.),
        ("drift", "balanced",90,52.,lambda t:1+.25*math.sin(t/25),None,200.,0.),
        ("cpu_sensitive", "autopilot",90,70.,lambda t:1.,None,22.,1.4),
        ("random_scenes", "battery",60,55.,None,None,200.,0.),
        ("quality", "quality",90,50.,lambda t:1.,None,200.,0.),
        ("refresh", "autopilot",90,60.,lambda t:1.,"refresh",200.,0.),
        ("charger", "battery",60,60.,lambda t:1.,"charger",200.,0.),
        ("external", "autopilot",90,60.,lambda t:1.,"external",200.,0.),
    ]
    rows=[]
    for name,obj,hz,fps,load,event,cpu,slope in cases:
        for i in range(a.seeds):
            seed=1000+37*i
            rng=random.Random(seed)
            scene=[rng.uniform(.8,1.25) for _ in range(12)]
            fn=load or (lambda t:scene[min(len(scene)-1,max(0,int(t//20)))])
            game=SharedCPU(name,fps,load=lambda t:fn(t-1000),seed=seed,cpu_base=cpu,cpu_slope=slope)
            rig=make_rig(game,objective=obj,refresh=hz)
            power=QuantizedPower(user_tdp=15,minimum=4)
            rig.power=power; rig.engine.power=power; rig.sensors.power=power
            rig.service.governor.actuator=power
            # The released baseline predates the experimental flag. Only the
            # explicitly selected external legacy baseline may omit it.
            governor = rig.service.governor
            external_legacy = a.experimental == "0" and a.repo.resolve() != Path(__file__).resolve().parents[1]
            actual_mode = getattr(governor, "experimental_hpcg", False) if external_legacy else governor.experimental_hpcg
            assert actual_mode == (a.experimental == "1"), "Unexpected governor mode"
            if not external_legacy:
                expected_startup = not actual_mode and os.environ.get("GFG_STARTUP_GUARD", "1").strip() == "1"
                assert governor.startup_guard == expected_startup, "Unexpected startup mode"
                expected_response = not actual_mode and os.environ.get("GFG_RESPONSE_GUARD", "1").strip() == "1"
                assert governor.response_guard == expected_response, "Unexpected response mode"
                expected_recovery = not actual_mode and os.environ.get("GFG_RECOVERY_GUARD", "1").strip() == "1"
                assert governor.recovery_guard == expected_recovery, "Unexpected recovery mode"
            trace=[]; bad=0; streak=0; worst=0; slider=None
            for t in range(240):
                if event=="refresh" and t==120: rig.engine.refresh=60
                if event=="charger" and t in (60,120,180):
                    rig.sensors.external_power=not rig.sensors.external_power
                    power.steamos_power_source()
                if event=="external" and t==100:
                    slider=14 if abs(power.tdp-14)>.05 else 11
                    assert slider!=power.tdp and slider!=15
                    power.steam_slider(slider)
                rig.engine.step(); rig.sensors.step()
                snap=rig.service.tick()
                gov=snap.get("governor") or {}; pilot=snap.get("pilot") or {}
                live=snap.get("live") or {}; policy=snap.get("policy") or {}
                cap=rig.engine.cap; real=rig.engine.rate
                failed=bool(cap and (real<.95*cap or (live.get("pace") is not None and live["pace"]<.93)))
                bad+=int(failed); streak=streak+1 if failed else 0; worst=max(worst,streak)
                assert 4<=power.tdp<=15, (name,seed,t,power.tdp)
                trace.append([t,power.tdp,round(power.draw,5),round(real,5),cap,pilot.get("point"),
                              pilot.get("phase"),policy.get("state"),gov.get("stable"),gov.get("owned"),
                              gov.get("probing"),gov.get("settled"),live.get("pace"),rig.engine.sends,
                              power.writes,gov.get("paused")])
                rig.clock.t+=1
            assert len(trace)==240 and sum(bool(row[4]) for row in trace)>150,(name,seed)
            if event=="external":
                assert power.tdp==slider and not power.owned,(name,seed,power.tdp,power.owned,slider)
            writes=power.writes
            rig.service.stop()
            assert not power.owned and power.tdp==(slider if event=="external" else 15),(name,seed,power.tdp)
            rows.append({"case":name,"seed":seed,"apu_draw_w":statistics.fmean(row[2] for row in trace),
                         "model_device_wh":sum(row[2]+4 for row in trace)/3600,
                         "tdp_cap_w":statistics.fmean(row[1] for row in trace),
                         "base_fps":statistics.fmean(row[3] for row in trace),
                         "pace_or_fps_bad_s":bad,"max_bad_s":worst,"writes":writes,
                         "trace_sha256":hashlib.sha256(json.dumps(trace,separators=(",",":")).encode()).hexdigest()})
    assert len(rows)==len(cases)*a.seeds
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(rows,indent=2))
    print("Executed",len(rows),"full Service runs;",len(rows)*240,"ticks")
    for k in ("model_device_wh","base_fps","pace_or_fps_bad_s","writes"):
        print(k,round(statistics.fmean(r[k] for r in rows),5))


if __name__=="__main__":
    main()
