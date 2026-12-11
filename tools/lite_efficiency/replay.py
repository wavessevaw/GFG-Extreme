"""Replay changing HUD telemetry and single-network actions at all supported scales."""
import hashlib
import json
import random
import statistics
import sys
import time
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "py_modules"))
from gfg_plugin.kedavra.hud_render import render, SCALES
from gfg_plugin.lite_hud import items_for
from gfg_plugin.kng_runtime import SingleRisk

rng = random.Random(411)
model = SingleRisk.load()
for stage in ("hud", "prediction"):
    digest = hashlib.sha256()
    samples = []
    for i in range(480):
        if stage == "hud":
            snapshot = dict(live=dict(fps=rng.randrange(23, 93), real=rng.randrange(23, 42)),
                            engine=dict(state="active"), refresh=90,
                            governor=dict(tdp_w=rng.randrange(50, 151) / 10))
            items = items_for(snapshot)
            start = time.process_time_ns()
            result = render(items, SCALES[i % 3])[2]
        else:
            history = [[rng.random() for _ in range(16)] for _ in range(12)]
            start = time.process_time_ns()
            value = model.predict(history, 9, (8, 9, 10)[i % 3], 30, 25)
        samples.append(time.process_time_ns() - start)
        digest.update(result if stage == "hud" else json.dumps(value).encode())
    print(json.dumps(dict(stage=stage, sha256=digest.hexdigest(), median_us=statistics.median(samples)/1000,
                          p95_us=sorted(samples)[455]/1000, cpu_ms=sum(samples)/1e6)), flush=True)
