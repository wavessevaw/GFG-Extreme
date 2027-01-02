"""Reproduce the 7 MiB /var case with actual Decky payloads and loader.
Only statvfs, partition identity and privileged system actions are simulated.
Run python3 tools/validate_7mib.py NEW.zip OLDER.zip ... with Linux host dependencies.
"""
import os
import sys
import hashlib
from pathlib import Path
import tempfile
from types import SimpleNamespace
import zipfile
from unittest.mock import patch


def check(archives):
    with tempfile.TemporaryDirectory() as work:
        base=Path(work)
        def unpack(a,n):
            with zipfile.ZipFile(a) as z:
                assert not z.testzip()
                assert all(n.startswith("GFG-Extreme/") and '..' not in Path(n).parts for n in z.namelist())
                z.extractall(base/n)
            return base/n/'GFG-Extreme'
        plugin=unpack(archives[0],"new")
        sys.path.insert(0,str(plugin/'py_modules'))
        from gfg_plugin.kedavra.install import Installer, _run
        from gfg_plugin.kedavra import storage
        assert (plugin/'runtime/share/licenses').is_dir()
        for index,prior in enumerate([None,*archives[1:]]):
            with tempfile.TemporaryDirectory(dir=base) as tmp:
                root=Path(tmp)
                stock=root/'usr/bin/gamescope'
                stock.parent.mkdir(parents=True)
                stock.write_bytes(b"stock")
                home=root/"home"
                home.mkdir()
                def run(cmd,**kw):
                    if cmd[0] in ('sh','systemctl','findmnt','setcap'):
                        return 0,''
                    if '--library-path' in cmd and os.environ.get('KFG_QA_GLES_DIR'):
                        cmd=list(cmd)
                        cmd[cmd.index('--library-path')+1]+=os.pathsep+os.environ['KFG_QA_GLES_DIR']
                    return _run(cmd,**kw)
                i=Installer(plugin,home/'deck',root=root,run=run)
                if prior:
                    old=unpack(prior,'old'+str(index))
                    i.var.mkdir(parents=True)
                    (old/'runtime').rename(i.runtime)
                    i._fix_modes(i.runtime)
                label=i.installed_version() or "fresh"
                def fakefs(path):
                    free=128 if home in (Path(path),*Path(path).parents) else 7
                    return SimpleNamespace(f_frsize=4096, f_bsize=4096, f_flag=0, f_bavail=free*256)
                staged=[]
                def measure(dst):
                    original(dst)
                    size=0
                    for p in (dst,*dst.rglob('*')):
                        s=p.lstat()
                        if s.st_nlink==1 or p.is_dir():
                            size+=s.st_blocks*512
                    assert size+storage.RESERVE < 7*1024*1024, size
                    staged.append((round(size/1048576,3), (dst/storage.LINK).is_symlink()))
                original=i._stage_runtime
                i._stage_runtime=measure
                with patch.object(os,'statvfs',side_effect=fakefs), patch.object(storage,'_same_volume',return_value=False):
                    for _ in range(2):
                        assert i.install()['needs_reboot']
                        assert i.installed_version()==i.bundled_version()
                        assert not (i.var/"runtime.new").exists()
                        assert not (i.runtime/"share/licenses").exists()
                        assert not (i.runtime/"bin/gamescope").is_symlink()
                        assert not i._missing_libs(i.runtime)
                        for p in i.bundle.rglob('*'):
                            name=p.relative_to(i.bundle)
                            if not p.is_file() or name.parts[:2]==('share','licenses'):
                                continue
                            assert p.read_bytes()==(i.runtime/name).read_bytes(),name
                        assert stock.read_bytes()==b"stock"
                print(label,'->',i.bundled_version(),'staged MiB / overflow (install, repeat)',staged)
                if label.startswith("kedavra-5.0.0"):
                    assert not any(external for size,external in staged)
                print("PASS",hashlib.sha256((i.runtime/"bin/gamescope").read_bytes()).hexdigest()[:12])


if __name__=="__main__":
    check(sys.argv[1:])
