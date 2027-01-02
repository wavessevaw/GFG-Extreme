# SPDX-License-Identifier: GPL-3.0-or-later
"""Private per-user loader registration. Does not edit launch options or SteamOS."""
import os
from pathlib import Path
import subprocess

# The privileged Decky backend never opens user-selected paths for writing.
# An isolated, unprivileged helper owns the manifest and immutable library file.
_HELPER = r"""
import hashlib,json,os,sys,tempfile
from pathlib import Path
home=Path(sys.argv[1])
directory=home/'.local/share/vulkan'
registration=directory/'implicit_layer.d/VkLayer_GFG_Eclipse_Direct.json'
assets=directory/'gfg-eclipse-direct'
name='VK_LAYER_GFG_direct'
def replace(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(data)
        os.replace(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)
if registration.is_symlink() or assets.is_symlink():
    sys.exit(2)
old=None
if registration.exists():
    info=json.loads(registration.read_text())['layer']
    old=Path(info['library_path'])
    if info.get('name')!=name or old.parent!=assets or not old.name.startswith('libGFGDirect-') or old.suffix!='.so':
        sys.exit(2)
if sys.argv[2]=='remove':
    if old:
        registration.unlink()
        old.unlink(missing_ok=True)
    try: assets.rmdir()
    except OSError: pass
else:
    data=sys.stdin.buffer.read()
    assert data.startswith(b'\x7fELF\x02\x01') and len(data)<2**22
    target=assets/('libGFGDirect-'+hashlib.sha256(data).hexdigest()+'.so')
    replace(target,data)
    document={'file_format_version':'1.1.2','layer':{
        'name':name,'type':'GLOBAL','api_version':'1.3.0','implementation_version':'1',
        'description':'Eclipse Direct, per-game opt-in','library_path':str(target),
        'enable_environment':{'GFG_DIRECT':'1'},'disable_environment':{'GFG_DIRECT_DISABLE':'1'}}}
    replace(registration,(json.dumps(document)+'\n').encode())
    if old and old!=target: old.unlink(missing_ok=True)
"""
def register(home: Path, plugin: Path, remove: bool = False) -> bool:
    try:
        st = home.stat()
        if not st.st_uid:
            return False
        credentials = {}
        if os.geteuid() == 0:
            credentials = dict(user=st.st_uid, group=st.st_gid, extra_groups=[])
        elif st.st_uid != os.geteuid():
            return False
        payload = b"" if remove else (plugin / "direct/libGFGDirect.so").read_bytes()
        result = subprocess.run(
            ["/usr/bin/python3", "-IS", "-c", _HELPER, str(home), "remove" if remove else "install"],
            input=payload, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=6,
            cwd="/", env={"HOME":str(home), "PATH":"/usr/bin:/bin"}, **credentials)
        return result.returncode == 0
    except (OSError, subprocess.SubprocessError, ValueError):
        return False
