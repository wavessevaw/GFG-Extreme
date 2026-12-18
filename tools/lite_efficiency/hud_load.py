"""Measure both variable and recurring readings. CPU time covers rendering only."""
import hashlib
import json
from pathlib import Path
import random
import resource
import statistics
import sys
import time

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "py_modules"))
from gfg_plugin.kedavra.hud_render import render, SCALES
from gfg_plugin.lite_hud import items_for

for scale in SCALES:
    for kind in ("variable", "recurring"):
        digest = hashlib.sha256()
        samples = []
        rng = random.Random(412)
        for i in range(480):
            if kind == "variable":
                fps, real, watts = rng.randrange(23, 93), rng.randrange(23, 42), rng.randrange(50, 151)/10
            else:
                fps, real, watts = 90-i%4, 30-i%3, 8+(i%6)/10
            items = items_for(dict(live=dict(fps=fps, real=real), engine=dict(state="active"),
                                   refresh=90, governor=dict(tdp_w=watts)))
            start = time.process_time_ns()
            pixels = render(items, scale)[2]
            samples.append(time.process_time_ns()-start)
            digest.update(pixels)
        print(json.dumps(dict(stage=kind,scale=scale,sha256=digest.hexdigest(),
                              median_us=statistics.median(samples)/1000,p95_us=sorted(samples)[455]/1000,
                              total_ms=sum(samples)/1e6, peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)),flush=True)
