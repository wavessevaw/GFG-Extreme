"""Verify extracted Decky trees and exercise installation in a private root only."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

base, final = (Path(p).resolve() for p in sys.argv[1:])
source = Path(__file__).resolve().parents[2]


def files(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).digest()
            for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}


old, new = files(base), files(final)
assert old.keys() == new.keys(), old.keys() ^ new.keys()
changed = {p for p in new if old[p] != new[p]}
assert changed == {
    "dist/index.js", "package.json", "py_modules/gfg_plugin/coexist.py",
    "py_modules/gfg_plugin/plugin.py", "py_modules/gfg_plugin/paths.py",
    "py_modules/gfg_plugin/kedavra/hud_render.py",
}, sorted(changed)
for path in changed:
    assert (source / path).read_bytes() == (final / path).read_bytes(), path
assert json.loads((final / "plugin.json").read_text())["name"] == "GFG Extreme Lite"
assert json.loads((final / "package.json").read_text())["version"] == "4.1.2-Lite.test.2"
assert "py_modules/gfg_plugin/data/kng-single.json" in new
sys.path.insert(0, str(final / "py_modules"))
from gfg_plugin.engine_gate import gate
from gfg_plugin.kedavra.install import Installer, _run, LOADER
from gfg_plugin import paths


def run(argv, **kwargs):
    if argv[0] in ("setcap", "systemctl"):
        return 0, ""
    assert Path(argv[0]).name == LOADER and argv[1] == "--library-path", argv
    assert sandbox in Path(argv[0]).resolve().parents
    if os.environ.get("KFG_QA_GLES_DIR"):
        argv[2] += os.pathsep + os.environ["KFG_QA_GLES_DIR"]
    return _run(argv, **kwargs)


with tempfile.TemporaryDirectory() as work:
    sandbox = Path(work).resolve()
    app = Installer(final, sandbox / "home", root=sandbox / "system", run=run)
    app.target.parent.mkdir(parents=True)
    app.target.write_text("stock")
    v = app.bundled_version()
    assert paths.VERSION == "4.1.2-Lite.test.2"
    assert v == "kedavra-4.1.2-Lite.test.1"
    assert gate(None, v, False, "now", {})["state"] == "install"
    assert gate((base / "runtime/VERSION").read_text().strip(), v, True,
                "now", {"boot_id": "previous"})["state"] == "ready"
    for _ in range(2):
        result = app.install()
        assert result["installed"] == v == app.installed_version()
        assert app.target.read_text() == "stock"
        assert not (app.var / "runtime.new").exists()
print("PASS", len(new), "files, identical runtime and KNG, loader and Gamescope, sandbox install and update")
