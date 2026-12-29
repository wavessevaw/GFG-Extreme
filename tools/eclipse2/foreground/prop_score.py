# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare motion-compensated prop contours against the original native view.
Use after replay102.py, e.g. python prop_score.py pistol90-35 base candidate
The mask is rendered from separate geometry and is never passed to the FG."""
from replay102 import frames
import cv2 as cv
import sys
import numpy as np
from pathlib import Path
import csv
cv.setNumThreads(1)
def run(key, model):
    root=Path('visual')
    scene=key.split('-')[0]
    ref=frames(root/(scene+'.raw'))
    masks=np.memmap(root/(scene+'.alpha'),dtype=np.uint8,mode='r').reshape(-1,800,1280)
    results=frames(Path(model)/(key+'.raw'))
    trace=(Path(model)/(key+'.log')).read_text().splitlines()
    area=np.s_[340:795,510:1195] if not scene.startswith('fast') else np.s_[260:795,242:735]
    rows=[]
    prev=None
    def luma(x):return cv.cvtColor(x,cv.COLOR_RGBA2GRAY)
    for line in trace:
        if not line.startswith("T "):continue
        _,tick,source,mode,delay,*_=line.split()
        t=int(tick)
        if t<6:continue
        n=t-int(delay)
        assert 0<=n<len(ref)
        mask=masks[n][area]
        m=(mask>190).astype('uint8')
        edge=cv.dilate(m,np.ones((11,11),'uint8'))!=cv.erode(m,np.ones((11,11),'uint8'))
        body=m>0
        y=luma(results[t][area])
        target=luma(ref[n][area])
        err=y.astype('float32')-target
        e=np.abs(err)
        jump=float('nan')
        if prev is not None:
            pts=cv.goodFeaturesToTrack(last_target,140,.01,6,mask=last_mask,blockSize=5)
            if pts is not None and len(pts)>4:
                dst,st,cost=cv.calcOpticalFlowPyrLK(last_target,target,pts,None,winSize=(11,11),maxLevel=2)
                ok=(st.ravel()>0)&(cost.ravel()<15)
                if ok.sum()>4:
                    dx,dy=np.median((dst-pts)[ok,0,:],axis=0)
                    align=cv.warpAffine(prev,np.array([[1.,0.,dx],[0.,1.,dy]],np.float32),err.shape[::-1])
                    jump=np.abs(align-err)[edge].mean()
        prev=err;last_target=target;last_mask=m
        bg=cv.absdiff(luma(results[t][:250]),luma(ref[n][:250])).mean()
        rows.append((t,n,mode,e[body].mean(),e[edge].mean(),100*(e[edge]>50).mean(),jump,bg))
    with open(Path(model)/(key+'.csv'),'w') as f:
        w=csv.writer(f)
        w.writerow(('slot','native','mode','body','edge','edge_gt50_pct','edge_change','sky'))
        w.writerows(rows)
    for mode in ['*','B','P','S','N']:
        vals=[x[3:] for x in rows if mode=='*' or x[2]==mode]
        if vals:print(key, model,mode,len(vals),np.nanmean(vals,axis=0).round(3))
if __name__=='__main__':
    for model in sys.argv[2:]:run(sys.argv[1],model)
