"""Model a small persistent gain in GPU headroom on an already locked game."""
from pathlib import Path
import json, sys, statistics
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from sandbox.run import make_rig, play
from sandbox.vdeck import VGame
result = {}
for mode in ("autopilot","battery"):
    rig=make_rig(VGame("g",45,lambda t:1.0 if t < 1900 else 1.08),objective=mode)
    play(rig,900)
    initial={"tdp":rig.power.tdp,"cap":rig.engine.cap,"locked":rig.service.governor.stable}
    play(rig,1800)
    events=[e for e in rig.log if e["src"]=="governor" and e["kind"] in ("governor-unlocked","governor-floor","governor-stable","governor-tdp")]
    result[mode]={"initial":initial,"tdp":rig.power.tdp,"cap":rig.engine.cap,"real":rig.engine.rate,"median_real_last_300s":statistics.median(r["rate"] for r in rig.timeline[-300:]), "p5_real_last_300s":sorted(r["rate"] for r in rig.timeline[-300:])[14],"events":events}
print(json.dumps(result, indent=2))
