# SPDX-License-Identifier: GPL-3.0-or-later
"""One delayed arrival at 45 -> 90, one abrupt right-stick release.
Use the 'new' folder and 'visual/market90.raw' produced by visual.sh.
No generated images or input samples go back into the reference.
"""
from pathlib import Path
import numpy as np
import sys
import csv
import subprocess as sp
import os
from tempfile import TemporaryDirectory
import cv2 as cv
root=Path(sys.argv[1]).resolve()
model=root/'new'
native=np.memmap(root/'visual/market90.raw','u1','r').reshape(-1,800,1280,4)
ticks=[0,2,4,6,9,11]
data=native[ticks].tobytes()
cv.setNumThreads(1)
def run(t,folder):
    env={**os.environ,'KFG_REPLAY_PRESENT':'0','KFG_REPLAY_HZ':'90','KFG_REPLAY_SPARE':'0'}
    env.pop('KFG_REPLAY_PAD',None)
    if t:
        pad=np.zeros((12,6))
        pad[:t,0]=.75
        axes=folder/'pad.txt'
        np.savetxt(axes,pad)
        env['KFG_REPLAY_PAD']=str(axes)
    p=sp.run([model/'trace',model,'45',*map(str,ticks)],check=True,input=data,capture_output=True,env=env)
    lines=[x.split() for x in p.stderr.decode().splitlines()]
    steps=[x for x in lines if x[0]=='T' and x[3] in ('P','B','S')]
    assert len(steps)*800*1280*4==len(p.stdout)
    idx=next(i for i,row in enumerate(steps) if row[1]=='8' and row[3]=='P')
    warp=np.frombuffer(p.stdout,'u1').reshape(-1,800,1280,4)[idx]
    shift=next((float(x[3]) for x in lines if x[:2]==['ADJUST','8']),0.)
    return shift,warp
def y(x):
    return cv.cvtColor(x,cv.COLOR_RGBA2GRAY).astype('i2')
with TemporaryDirectory() as path, (root/'review/edge.csv').open('w',newline='') as out:
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['release_at','brake','changed_pct','mae_if_stopped','mae_if_continued'])
    _,base=run(0,Path(path))
    for tick in (0,6,7,8,9):
        brake,pixels=run(tick,Path(path))
        changed=np.mean(np.any(pixels!=base,axis=2))
        if tick==9:assert changed==0 and brake==0
        if tick==8:assert changed>0 and brake<0
        row=[tick or 'no input',round(brake,4),round(100*changed,4),
             *[round(np.mean(np.abs(y(pixels)-y(native[j]))),5) for j in (6,7)]]
        w.writerow(row)
        print(*row,flush=True)
