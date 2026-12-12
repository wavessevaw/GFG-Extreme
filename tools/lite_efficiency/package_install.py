"""Exercise the Lite installer with two real ZIPs in a temporary OS root."""
import os
from pathlib import Path
import sys
import tempfile
import zipfile

with tempfile.TemporaryDirectory() as work:
    tmp = Path(work)
    for i, archive in enumerate(sys.argv[1:]):
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            z.extractall(tmp / str(i))
    stock, fixed = [tmp / str(i) / "GFG-Extreme" for i in range(2)]
    sys.path.insert(0, str(fixed / "py_modules"))
    from gfg_plugin.kedavra.install import Installer, _run
    def runner(args, **kwargs):
        if args[0] in ("setcap", "systemctl"):
            return 0, ""
        if "--library-path" in args and os.environ.get("LAB_GLES"):
            args = args.copy()
            args[args.index("--library-path") + 1] += ":" + os.environ["LAB_GLES"]
        return _run(args, **kwargs)
    for name, sequence in (("clean", [fixed, fixed]), ("upgrade", [stock, fixed, stock])):
        root = tmp / name
        target = root / "usr/bin/gamescope"
        target.parent.mkdir(parents=True)
        target.write_bytes(b"stock")
        for plugin in sequence:
            inst = Installer(plugin, tmp / "home", root=root, run=runner)
            result = inst.install()
            assert result["needs_reboot"] and inst.installed_version() == inst.bundled_version()
            assert not (inst.var / "runtime.new").exists() and target.read_bytes() == b"stock"
            print(name, inst.installed_version())
