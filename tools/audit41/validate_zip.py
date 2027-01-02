"""Preflight the Decky ZIP on Linux. Only setcap, boot-unit and power commands are simulated."""
import hashlib
import json
import os
from pathlib import Path
import shutil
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
    expected = {"copy", "reduce", "me", "stats", "select", "warp", "post", "smaa_edge",
                "smaa_weight", "smaa_blend", "sr_inverse", "sr_merge"}
    if paths.VERSION in ("4.1.0", "4.1.0-Pro", "4.1.1-Pro.test.1", "4.1.1-Pro.test.2", "4.1.1-Pro.test.3", "4.1.1-Pro.test.4", "4.1.1-Pro", "4.1.2-Pro", "5.0.0-Pro") or paths.VERSION.startswith("4.1.1-blade."):
        expected.add("sep6")
        assert all(key in binary for key in (b"sr_single_capable", b"sr_model_active", b"sr_reconstruction_frames", b"gpu_sr_us_last"))
        assert b"kfg_sr_light" not in binary
        if paths.VERSION.startswith("4.1.1-blade.") or paths.VERSION in ("4.1.0-Pro", "4.1.1-Pro.test.1", "4.1.1-Pro.test.2", "4.1.1-Pro.test.3", "4.1.1-Pro.test.4", "4.1.1-Pro", "4.1.2-Pro", "5.0.0-Pro"):
            assert all(key in binary for key in (b"blade_path_reason", b"blade_applied", b"blade_active"))
    if paths.VERSION.startswith("4.1.1-dual."):
        expected.add("sep6")
        assert b"kfg_sr_light" in binary and b"sr_dual_capable" in binary
        if paths.VERSION == "4.1.1-dual.3":
            assert all(key in binary for key in (b"sr_model_active", b"sr_light_frames", b"sr_ultra_frames", b"sr_gpu_over_budget", b"gpu_sr_us_last", b"gpu_focus_chain_us_last", b"gpu_blade_us_last"))
    assert {p.stem.removeprefix("kfg_") for p in shaders} == expected
    assert all(p.read_bytes() in binary for p in shaders)
    if paths.VERSION in ("4.1.2-Pro","5.0.0-Pro"):
        assert all(key in binary for key in (b"flip_ontime", b"flip_ns", b"analysis_before_wait"))
    assert (plugin/"bench/kfg_stacktest").is_file()
    assert (plugin/"runtime/VERSION").read_text().strip() == "kedavra-" + (
        "4.1.1-Pro.test.1" if paths.VERSION == "4.1.1-Pro.test.2" else paths.VERSION)
    assert b"kfg_blade" in binary and b"blade_capable" in binary
    fields=dict(blade_capable=True,blade_enabled=True,blade_frames=17)
    if paths.VERSION == "4.1.0-audit.2" or paths.VERSION.startswith(("4.1.0-rc.", "4.1.1-dual.")):
        assert all(key in binary for key in (b"blade_active", b"focus_active", b"sr_active"))
        fields["blade_active"] = True
        assert b"set_core" in (plugin/"dist/index.js").read_bytes()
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
        # A headless lab image can supply its missing system GLES dispatcher
        # separately. Keep the candidate's actual library directory first.
        graphics = os.environ.get("KFG_QA_GLES_DIR")
        if graphics and "--library-path" in args:
            if {p.name for p in Path(graphics).iterdir()} != {"libGLESv2.so.2"}:
                raise ValueError("QA GLES directory must contain only libGLESv2.so.2")
            args = list(args)
            index = args.index("--library-path") + 1
            args[index] += os.pathsep + str(Path(graphics).resolve())
        return _run(args, **kw)
    i=Installer(plugin,tmp/"home",root=root,run=runner)
    if previous:
        with zipfile.ZipFile(previous) as old:
            old.extractall(tmp/"old")
        older=Installer(tmp/"old/GFG-Extreme",tmp/"home",root=root,run=runner)
        # The previous archive can itself be unlaunchable on the host. Model
        # the files of an installed blade.3, then exercise the real updater.
        older.var.mkdir(parents=True)
        shutil.copytree(older.bundle, older.runtime)
        older._fix_modes(older.runtime)
        assert older.installed_version()==older.bundled_version()
    else:
        assert i.installed_version() is None
    for _ in range(2):
        result=i.install()
        assert result["needs_reboot"] and i.installed_version()==i.bundled_version()
        for d in (i.var,i.runtime,i.runtime/"lib",i.runtime/"bin"):
            assert d.stat().st_mode & 0o555 == 0o555
    if paths.VERSION in ("4.1.2-Pro","5.0.0-Pro"):
        if previous:
            assert older.install()["needs_reboot"]
            assert i.installed_version()==older.bundled_version()
            assert i.install()["needs_reboot"]
            assert i.installed_version()==i.bundled_version()
        assert i.uninstall()["ok"] and not i.unit.exists()
        assert (i.state/"disabled").exists()
    assert target.read_bytes()==b"stock"
    print(json.dumps({"zip":archive.name,"sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),
                      "verified_embedded_modules":len(shaders),"upgrade_from":previous.name if previous else None,
                      "lab_gles_dir":os.environ.get("KFG_QA_GLES_DIR"),"loader_and_version":"passed","system_services":"simulated"}))
