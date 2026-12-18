"""Use the same stack recorder for both sets of embedded post modules."""
from pathlib import Path
import hashlib
import random
import sys
import subprocess

base, test = map(Path, sys.argv[1:])
for native in (True,False):
    width, height = (1280,800) if native else (1024,640)
    rng = random.Random(411)
    data = bytearray(rng.randbytes(width*height*4))
    data[3::4] = b'\xff'*(width*height)
    for flags in [[], ["--no-blade"], ["--blade-cycle"]]:
        outputs=[]
        for path in (base,test):
            args=[test/"kfg_stacktest",path,*(["--native"] if native else []),*flags]
            outputs.append(subprocess.check_output(args,input=data*2))
        assert outputs[0]==outputs[1] and len(outputs[0])==1280*800*8
        print(width, flags, hashlib.sha256(outputs[1]).hexdigest())
