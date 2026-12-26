# SPDX-License-Identifier: GPL-3.0-or-later
"""Reconstruct every display slot from the production predictor trace, including holds."""
import os
import sys
import subprocess
from pathlib import Path
import numpy as np

def frames(path):
    return np.memmap(path, dtype=np.uint8, mode='r').reshape(-1,800,1280,4)

def render(root,model,case):
    scene,rate=case.split(':')
    src=frames(root/'visual'/(scene+'.raw'))
    if rate=="jitter":
        ticks=[0,2,5,9,12,14,16,20,25]
    elif rate=="late":
        ticks=[0,2,5,9,12,14,16,21,24,26]
    else:
        n=int(2*float(rate))
        ticks=[(180*i+n-1)//n for i in range(len(src)) if (180*i+n-1)//n<len(src)]
    folder=root/model
    proc=subprocess.run([folder/'trace',folder,'45',*map(str,ticks)],input=src[ticks].tobytes(),
                        capture_output=True,check=True,env={**os.environ,'KFG_REPLAY_PRESENT':'1'})
    stream=iter(np.frombuffer(proc.stdout,np.uint8).reshape((-1,800,1280,4)))
    filtered={int(x.split()[1]) for x in proc.stderr.decode().splitlines() if x.startswith('E ')}
    prev=src[0]
    (folder/(case+'.log')).write_bytes(proc.stderr)
    with (folder/(case+'.raw')).open('wb') as out:
        for line in proc.stderr.decode().splitlines():
            if not line.startswith("T "):continue
            _,tick,index,mode,delay,phase,*_=line.split()
            t,j=int(tick),int(index)
            assert out.tell()==t*1280*800*4
            prev=next(stream) if t in filtered else src[ticks[j]] if mode=='N' else src[ticks[j-1]] if mode=='C' else prev if mode=='R' else next(stream)
            prev.tofile(out)
    assert next(stream,None) is None
    print(model,case,t+1,flush=True)

if __name__=='__main__':
    for case in sys.argv[3:]:
        render(Path(sys.argv[1]).resolve(),sys.argv[2],case)
