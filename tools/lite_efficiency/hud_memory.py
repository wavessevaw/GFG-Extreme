"""Measure peak RSS of fresh Python processes for a changing 800p HUD."""
import json
import random
import resource
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'py_modules'))
from gfg_plugin.kedavra.hud_render import render
from gfg_plugin.lite_hud import items_for

rng = random.Random(411)
for i in range(1000):
    items = items_for(dict(live=dict(fps=rng.randrange(23, 93), real=rng.randrange(23, 42)),
                           engine=dict(state='active'), refresh=90,
                           governor=dict(tdp_w=rng.randrange(50, 151) / 10)))
    render(items)
print(json.dumps(dict(peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
