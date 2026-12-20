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
def plugin_only(files):
    return {p:h for p,h in files.items() if not p.startswith("runtime/")}


a,b = plugin_only(old),plugin_only(new)
assert b.keys() - a.keys() == {"py_modules/gfg_plugin/kng_predictive_battery.py"}
assert not a.keys() - b.keys()
changed = {p for p in b if a.get(p) != b[p]}
expected = {"package.json","plugin.json","dist/index.js","py_modules/gfg_plugin/paths.py",
            "py_modules/gfg_plugin/kng_runtime.py","py_modules/gfg_plugin/service.py",
            "py_modules/gfg_plugin/governor.py",
            "py_modules/gfg_plugin/kng_predictive_battery.py","py_modules/gfg_plugin/rates.py"}
assert json.loads((base/"package.json").read_text())["version"] == "4.1.3-Lite.predictive.4"
assert changed == expected, changed
for path in changed:
    assert (source / path).read_bytes() == (final / path).read_bytes(), path
assert old["runtime/bin/gamescope"] != new["runtime/bin/gamescope"]
assert b'"predictive_version":5' in (final/"runtime/bin/gamescope").read_bytes()
assert new["py_modules/gfg_plugin/data/kng-single.json"] == old["py_modules/gfg_plugin/data/kng-single.json"]
if os.environ.get("KFG_MATCH_LIBS"):
    assert {p for p in new.keys() | old.keys() if p.startswith("runtime/") and
            new.get(p) != old.get(p)} == {"runtime/VERSION","runtime/bin/gamescope"}
assert json.loads((final / "plugin.json").read_text())["name"] == "GFG Extreme Lite"
version = "4.1.3-Lite.predictive.5"
assert json.loads((final / "package.json").read_text())["version"] == version
assert "py_modules/gfg_plugin/data/kng-single.json" in new
sys.path.insert(0, str(final / "py_modules"))
from gfg_plugin.engine_gate import gate
from gfg_plugin.kedavra.install import Installer, _run, LOADER
from gfg_plugin import paths


def run(argv, **kwargs):
    if argv[0] == "findmnt":
        return 1, ""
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
    assert paths.VERSION == version
    assert v == "kedavra-" + version
    assert gate(None, v, False, "now", {})["state"] == "install"
    prev = Installer(base, sandbox / "home", root=sandbox / "system", run=run)
    prev.install()
    assert gate(prev.installed_version(), v, True, "now", {"boot_id":"previous"})["state"] == "install"
    for _ in range(2):
        result = app.install()
        assert result["installed"] == v == app.installed_version()
        assert files(app.runtime) == files(final / "runtime")
        assert app.target.read_text() == "stock"
        assert not (app.var / "runtime.new").exists()
    prev.install()
    assert prev.installed_version() == "kedavra-" + json.loads((base/"package.json").read_text())["version"]
    assert app.target.read_text() == "stock"
    assert files(prev.runtime) == files(base / "runtime")
    app.install()
    assert app.uninstall()["ok"] and not app.unit.exists()
    assert app.target.read_text() == "stock"
print("PASS", len(new), "files, new Gamescope, identical KNG, sandbox install, update, rollback and uninstall")
