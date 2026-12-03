"""Preflight the Decky ZIP on Linux. Only setcap, boot-unit and power commands are simulated."""
import hashlib
import json
import os
from pathlib import Path
import py_compile
import sys
import tempfile
import zipfile

archive = Path(sys.argv[1])
previous = Path(sys.argv[2]) if len(sys.argv)>2 else None
with tempfile.TemporaryDirectory() as work:
    tmp = Path(work)
    with zipfile.ZipFile(archive) as z:
        if z.testzip():
            raise ValueError("ZIP CRC mismatch")
        for member in z.infolist():
            perm = member.external_attr >> 16
            if (member.is_dir() and perm & 0o555 != 0o555) or perm & 0o444 != 0o444:
                raise ValueError(f"{member.filename} inaccessible: {perm:o}")
        z.extractall(tmp)
    plugin = tmp/"GFG-Extreme"
    sys.path.insert(0,str(plugin/"py_modules"))
    from gfg_plugin.kedavra.install import Installer, _run
    from gfg_plugin import paths
    from gfg_plugin.service import Service
    for p in plugin.rglob("*.py"):
        py_compile.compile(str(p),doraise=True)
    assert paths.VERSION == json.loads((plugin/"package.json").read_text())["version"]
    binary=(plugin/"runtime/bin/gamescope").read_bytes()
    shaders=list((plugin/"bench").glob("*.spv"))
    assert shaders and all(p.read_bytes() in binary for p in shaders)
    assert b"kfg_blade" in binary and b"blade_capable" in binary
    fields=dict(blade_capable=True,blade_enabled=True,blade_frames=17)
    assert Service._engine_view(fields)==fields
    libs=plugin/"runtime/lib"
    assert (libs/"libsamplerate.so.0").is_file()
    assert not list(libs.glob("libSDL3*")) and not list(libs.glob("libpulse*"))
    root=tmp/"system"
    target=root/"usr/bin/gamescope"
    target.parent.mkdir(parents=True)
    target.write_bytes(b"stock")
    def runner(args, **kw):
        if args[0] in ("setcap","systemctl","sh","findmnt"):
            return 0,""
        return _run(args, **kw)
    i=Installer(plugin,tmp/"home",root=root,run=runner)
    if previous:
        with zipfile.ZipFile(previous) as old:
            old.extractall(tmp/"old")
        older=Installer(tmp/"old/GFG-Extreme",tmp/"home",root=root,run=runner)
        older.install()
        assert older.installed_version()==older.bundled_version()
    else:
        assert i.installed_version() is None
    for _ in range(2):
        result=i.install()
        assert result["needs_reboot"] and i.installed_version()==i.bundled_version()
        for d in (i.var,i.runtime,i.runtime/"lib",i.runtime/"bin"):
            assert d.stat().st_mode & 0o555 == 0o555
    assert target.read_bytes()==b"stock"
    print(json.dumps({"zip":archive.name,"sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),
                      "verified_embedded_modules":len(shaders),"upgrade_from":previous.name if previous else None,
                      "loader_and_version":"passed","system_services":"simulated"}))
