"""One process per Decky package. No access to real Steam services or power APIs."""
import asyncio
import hashlib
import inspect
import json
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace

package = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(package / "py_modules"))
sys.modules["decky"] = SimpleNamespace()
from gfg_plugin.plugin import Plugin
from gfg_plugin.coexist import Coexistence
from sandbox.run import make_rig, play
from sandbox.vdeck import VGame

assert package in Path(inspect.getfile(Plugin)).resolve().parents


async def replay():
    plugin = Plugin()
    plugin.device = "Steam Deck OLED"
    plugin._gate_cache = {"state":"ready"}
    compact = "panel" in inspect.signature(plugin.get_state).parameters
    full = sent = 0
    count = 0
    for mode in ("battery", "autopilot", "balanced", "quality"):
        for scene, gpu, cpu in (("gpu",45,180),("cpu",95,36),("mixed",58,52)):
            for refresh in (60,90):
                game = VGame(scene,gpu,cpu_fps=cpu,load=lambda t: 1.0 if int(t)//90 % 2 else .84)
                rig = make_rig(game,objective=mode,refresh=refresh)
                plugin.settings = rig.settings
                for _ in range(420):
                    play(rig,1)
                    plugin.state = rig.service.snapshot
                    plugin._gate_at = time.monotonic()
                    reference = await plugin.get_state()
                    panel = await plugin.get_state(True) if compact else reference
                    full += len(json.dumps(reference,separators=(",",":")).encode())
                    sent += len(json.dumps(panel,separators=(",",":")).encode())
                    count += 1
                print(mode,scene,refresh,hashlib.sha256(json.dumps(rig.timeline,sort_keys=True).encode()).hexdigest())
    print(json.dumps(dict(snapshots=count,full=full,panel=sent)),file=sys.stderr)


def compatibility_check():
    with tempfile.TemporaryDirectory() as work:
        home = Path(work)
        for i in range(25):
            d = home/"homebrew/plugins"/str(i)
            d.mkdir(parents=True)
            (d/"plugin.json").write_text(json.dumps({"name":f"Example {i}","api_version":1}))
        c = Coexistence(home)
        opens = [0]
        def audit(event, args):
            if event == "open" and str(args[0]).endswith("/plugin.json"):
                opens[0] += 1
        sys.addaudithook(audit)
        start = time.process_time_ns()
        for _ in range(600):
            assert c.control_error() == ""
        ms = (time.process_time_ns()-start)/1e6
        print(json.dumps(dict(plugins=25,checks=600,manifest_opens=opens[0],cpu_ms=ms)),file=sys.stderr)


asyncio.run(replay())
compatibility_check()
