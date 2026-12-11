"""Render the same changing Pro HUD at each atlas scale and emit byte hashes and CPU times."""
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "py_modules"))
from gfg_plugin.kedavra import hud

status = dict(state="active", refresh_ns=11111111, multiplier=3, base_fps=30)
for scale in hud.SCALES:
    digest = hashlib.sha256()
    times = []
    for frame in range(320):
        rate = 27 + frame % 4
        rates = dict(flips=90, sources=rate, real=rate, gen=rate * 2, repeat=90 - rate * 3)
        extra = dict(tdp_w=10, draw_w=9, sr_requested=frame % 2, temp_c=68 + frame % 5)
        items = hud.gfg_items(status, rates, extra, "standard")
        start = time.process_time_ns()
        _, _, pixels = hud.render(status, rates, scale, items)
        times.append(time.process_time_ns() - start)
        digest.update(pixels)
    times = sorted(times[40:])
    print(json.dumps(dict(scale=scale, sha256=digest.hexdigest(), median_us=times[len(times)//2]/1000)))
