"""One complete turn of both gauges, including every rounded end position."""
import hashlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve() / "py_modules"))
from gfg_plugin.kedavra import hud_render as r
from gfg_plugin.lite_hud import items_for

for scale in r.SCALES:
    digest = hashlib.sha256()
    for i in range(257):
        a,b = items_for(dict(live=dict(fps=i % 101, real=i % 91), engine=dict(state="active"),
                             governor=dict(tdp_w=4+(i % 111)/10), refresh=90))
        a.update(frac=i/256, rgb=(r.GREEN,r.YELLOW,r.RED,r.GREY)[i % 4])
        b.update(frac=1-i/256)
        digest.update(r.render([a,b], scale)[2])
    digest.update(r.render(items_for({}), scale)[2])
    print(scale, digest.hexdigest())
