"""Verify extracted Decky trees and exercise installation in a private root only."""
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

base, final = (Path(p).resolve() for p in sys.argv[1:])
source = Path(__file__).resolve().parents[2]


def files(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).digest()
            for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts}


old, new = files(base), files(final)
def plugin_only(files):
    return {p:h for p,h in files.items() if not p.startswith("runtime/")}


a,b = plugin_only(old),plugin_only(new)
previous = json.loads((base/"package.json").read_text())["version"]
version = "3.0.0"
assert previous in ("1.0.2", "2.0.0-beta.4", "2.0.0", "2.0.1-test.1", "3.0.0", "3.0.1-test.1", "3.0.1-test.2", "3.0.1-test.3", "3.0.0-interp.1", "3.0.0-interp.2","3.0.0-direct.1")
previous_protocol = 13 if previous == "3.0.0-direct.1" else 12 if previous == "3.0.0-interp.2" else 8 if previous == "1.0.2" else 11 if previous == "3.0.0-interp.1" else 10
assert (base/"runtime/VERSION").read_text().strip() == "kedavra-" + previous
assert f'"predictive_version":{previous_protocol},'.encode() in (base/"runtime/bin/gamescope").read_bytes()
assert "py_modules/gfg_plugin/eclipse.py" in b
assert not any("governor" in p or "kng" in p or "power" in p or "steamos_tdp" in p for p in b)
for path in b:
    assert (source / path).read_bytes() == (final / path).read_bytes(), path
if previous != version:
    assert old["runtime/bin/gamescope"] != new["runtime/bin/gamescope"]
engine=(final/"runtime/bin/gamescope").read_bytes()
assert b'"interpolation_only":true,"predictive":false,"predictive_version":13,' in engine
assert (final/"direct/libGFGDirect.so").read_bytes()[:6]==b"\x7fELF\x02\x01"
layer=json.loads((final/"direct/VK_LAYER_GFG_direct.json").read_text())["layer"]
assert layer["name"]=="VK_LAYER_GFG_direct" and layer["library_path"]=="./libGFGDirect.so"
for field in (b"direct_online",b"direct_packets",b"direct_checked",b"direct_matched",b"direct_motion",b"direct_pauses",
              b"pulse_turns", b"motion_lock", b"motion_locks", b"projection_checks",
              b"projection_misses", b"pulse_lead_samples", b"motion_safety", b"beat_gaps", b"beat_repaints", b"beat_late_skips",
              b"vector_real", b"vector_project", b"vector_between", b"vector_hold", b"vector_fallback",
              b"vector_retimed", b"vector_intent", b"vector_miss"):
    assert b'"' + field + b'":' in engine, field
if os.environ.get("KFG_MATCH_LIBS"):
    changed = {p for p in new.keys() | old.keys() if p.startswith("runtime/") and
               new.get(p) != old.get(p)}
    assert "runtime/VERSION" in changed and changed <= {"runtime/VERSION","runtime/bin/gamescope"}
assert json.loads((final / "plugin.json").read_text())["name"] == "GFG Eclipse"
assert json.loads((final / "package.json").read_text())["version"] == version
sys.path.insert(0, str(final / "py_modules"))
from gfg_plugin.engine_gate import gate
from gfg_plugin.kedavra import compatible_status
from gfg_plugin.kedavra.install import Installer, _run, LOADER
from gfg_plugin import paths

# Load the rollback ZIP's code under a separate package name. Its original
# gate correctly treats a newer, unknown runtime as a replacement.
sys.path.insert(0, str(base))
from py_modules.gfg_plugin.engine_gate import gate as previous_gate
from py_modules.gfg_plugin.eclipse import valid as previous_compatible
from py_modules.gfg_plugin.kedavra.install import Installer as PreviousInstaller

for protocol in (8, 9, 10, 11, 12, 13):
    status = dict(lite_capable=True, predictive_version=protocol, pulse_turns=0,
                  interpolation_only=(protocol>=11), predictive=(protocol<11),
                  fresh=True, time_ns=1, policy=0, req_multiplier=2, req_base_fps=0,
                  req_auto_floor=0, app_id=123, refresh_ns=11111111)
    assert previous_compatible(status) == (protocol == previous_protocol)
    assert compatible_status(status) == (protocol == 13)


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
    assert paths.VERSION == version and paths.CODENAME == "Direct"
    assert v == "kedavra-" + version + "+direct"
    assert gate(None, v, False, "now", {})["state"] == "install"
    prev = PreviousInstaller(base, sandbox / "home", root=sandbox / "system", run=run)
    prev.install()
    previous_runtime = files(prev.runtime)
    previous_bundle = files(base / "runtime")
    # Eclipse 1.0.2 copied the notices into /var as well as Decky.
    assert previous_runtime == {p:h for p,h in previous_bundle.items()
                                if previous == "1.0.2" or not p.startswith("share/licenses/")}
    upgrade=gate(prev.installed_version(), v, True, "now", {"boot_id":"previous"})
    assert upgrade["state"] == "install" and upgrade["update"] and not upgrade["replace"]
    bundle_files = files(final / "runtime")
    expected = {p:h for p,h in bundle_files.items() if not p.startswith("share/licenses/")}
    assert len(expected) < len(bundle_files), "missing bundled notices"
    # Model the free blocks reported by the Deck after staging directories.
    # Exercise the actual archive, loader and atomic exchange on disk.
    for _ in range(2):
        with patch.object(os, "statvfs", return_value=SimpleNamespace(f_frsize=4096, f_bavail=11*256)):
            result = app.install()
        assert not result["replaced_previous"]
        assert result["installed"] == v == app.installed_version()
        assert files(app.runtime) == expected
        assert files(final / "runtime") == bundle_files
        assert app.target.read_text() == "stock"
        assert not (app.var / "runtime.new").exists()
    record = {"version": v, "boot_id": "now"}
    assert gate(v, v, True, "now", record)["state"] == "reboot"
    assert gate(v, v, True, "next", record)["state"] == "ready"
    rollback = previous_gate(v, prev.bundled_version(), True, "now", {})
    assert rollback["state"] == "install" and rollback["update"] and rollback["replace"]
    assert prev.install()["replaced_previous"]
    assert prev.installed_version() == "kedavra-" + previous
    record = {"version": prev.bundled_version(), "boot_id": "now"}
    assert previous_gate(prev.installed_version(), prev.bundled_version(), False, "now", record)["state"] == "reboot"
    assert previous_gate(prev.installed_version(), prev.bundled_version(), True, "next", record)["state"] == "ready"
    assert app.target.read_text() == "stock"
    assert files(prev.runtime) == previous_runtime
    app.install()
    assert app.uninstall()["ok"] and not app.unit.exists()
    assert app.target.read_text() == "stock"
print("PASS", previous, "->", version, len(new), "files, presentation only, sandbox install, update, rollback and uninstall")
