"""Gamescope's user-owned final effect slot. Executed as the Steam session user."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

NAME = "KedavraBlade.fx"
ATOM = "GAMESCOPE_RESHADE_EFFECT"

def xprop(*args):
    return subprocess.check_output(["/usr/bin/xprop","-display",os.environ.get("DISPLAY",":0"),"-root",*args],
                                   stderr=subprocess.STDOUT,text=True,timeout=4).strip()

def run(enable, source):
    if not xprop("GAMESCOPE_XWAYLAND_SERVER_ID").endswith("= 0"):
        raise ValueError("Switch to Steam Gaming Mode to change Blade.")
    current=xprop(ATOM)
    ours=current.endswith('= "'+NAME+'"')
    if not enable:
        if ours:
            xprop("-remove",ATOM)
            if xprop(ATOM).endswith('= "'+NAME+'"'):
                raise ValueError("Blade is still selected in Gamescope.")
        return
    if ' = ' in current and not ours and not current.endswith('= ""'):
        raise ValueError("Gamescope already has another ReShade effect selected.")
    technique=xprop("GAMESCOPE_RESHADE_TECHNIQUE_IDX")
    if ' = ' in technique and not technique.endswith("= 0"):
        raise ValueError("Select technique index 0 in Gamescope before enabling Blade.")
    directory=Path.home()/".local/share/gamescope/reshade/Shaders"
    directory.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=directory,delete=False) as f:
        f.write(source)
    os.replace(f.name,directory/NAME)
    xprop("-f",ATOM,"8u","-set",ATOM,NAME)
    if not xprop(ATOM).endswith('= "'+NAME+'"'):
        raise ValueError("Gamescope effect selection could not be verified.")

if __name__=="__main__":
    try: run(sys.argv[1]=="on",sys.stdin.buffer.read())
    except (ValueError,OSError,subprocess.SubprocessError) as err:
        sys.exit(str(err))
