"""Replay actual service ticks and compare controller timelines between Pro checkouts."""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from sandbox.run import make_rig, play
from sandbox.vdeck import VGame

for mode in ("quality", "balanced", "battery", "autopilot"):
    for workload, gpu, cpu in (("gpu", 45, 180), ("cpu", 95, 36), ("mixed", 58, 52)):
        for refresh in (60, 90):
            game = VGame(workload, gpu, cpu_fps=cpu, load=lambda t: 1.0 if int(t)//90 % 2 else .84)
            rig = make_rig(game, objective=mode, refresh=refresh, boost=True)
            play(rig, 420)
            trace = json.dumps(rig.timeline, sort_keys=True).encode()
            print(mode, workload, refresh, hashlib.sha256(trace).hexdigest())
