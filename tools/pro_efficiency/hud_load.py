"""Variable readouts exercise cold arcs, eviction and warm tiles on a full HUD."""
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "py_modules"))
from gfg_plugin.kedavra import hud

status = dict(state="active", refresh_ns=11111111, multiplier=3, base_fps=30)
for scale in hud.SCALES:
    digest = hashlib.sha256()
    times = []
    for frame in range(480):
        rate = 15 + frame % 16
        rates = dict(flips=90, sources=rate, real=rate, gen=rate * 2, repeat=90 - rate * 3)
        extra = dict(tdp_w=4+(frame*7 % 110)*.1, draw_w=9, sr_requested=frame//60 % 2,
                     temp_c=57+frame % 25, battery=dict(percent=100-frame//5, hours_left=4-frame/120))
        items = hud.gfg_items(status, rates, extra, "standard")
        start = time.process_time_ns()
        _, _, pixels = hud.render(status, rates, scale, items)
        times.append(time.process_time_ns() - start)
        digest.update(pixels)
    times.sort()
    print(json.dumps(dict(scale=scale, sha256=digest.hexdigest(), total_ms=sum(times)/1e6,
                          median_us=times[240]/1e3, p95_us=times[456]/1e3,
                          peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)), flush=True)
