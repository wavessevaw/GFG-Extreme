"""Require a sustained lower cap, earlier discovery and a measured benefit in both modes."""
import json
import sys
from pathlib import Path

before, after = [json.loads(Path(path).read_text()) for path in sys.argv[1:]]
for mode in ("battery", "autopilot"):
    scene = mode + "-lighter"
    old, new = before[scene], after[scene]
    assert new["seconds_to_lower_held"] < old["seconds_to_lower_held"], scene
    assert new["tdp_avg"] < old["tdp_avg"], scene
    assert new["draw_avg_w"] < old["draw_avg_w"] - .1, scene
    assert new["smooth_pct"] >= old["smooth_pct"] - 1, scene
