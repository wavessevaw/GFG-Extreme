# SPDX-License-Identifier: GPL-3.0-or-later
"""Track the actual delivered background above the moving foreground.
Usage: python3 motion.py /path/to/visual.sh/results
"""
import sys
import csv
from pathlib import Path
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
def measure(prev,cur):
    # No seed, known motion, engine vectors or target pose in the tracker.
    opt=dict(winSize=(21,21),maxLevel=3)
    p=cv.goodFeaturesToTrack(prev,400,.01,12)
    q,valid,_=cv.calcOpticalFlowPyrLK(prev,cur,p,None,**opt)
    r,back,_=cv.calcOpticalFlowPyrLK(cur,prev,q,None,**opt)
    ok=(valid & back).ravel().astype(bool)
    ok&=np.linalg.norm(r[:,0]-p[:,0],axis=1)<.7
    ok&=(q[:,0,0]>=10)&(q[:,0,0]<1270)&(q[:,0,1]>=10)&(q[:,0,1]<255)
    assert ok.sum()>=40
    def yaw(points):
        return np.arctan((points[ok,0,0]-639.5)/772.)
    angle=yaw(p)-yaw(q)
    return float(np.median(angle)),len(angle)

if __name__=="__main__":
    root=Path(sys.argv[1])
    labels={'visual':'Reference','pro':'Pro 4.1.1','lite':'Lite 4.1.2','old':'Eclipse 1.0.1','new':'Eclipse 1.0.2'}

    f=(root/'review'/'motion.csv').open('w',newline='')
    w=csv.writer(f,lineterminator='\n')
    w.writerow('scenario model slot tracks step'.split())
    for scene in ['market90','market60','market90-uneven','market60-uneven','market90-20','market90-25']:
        for model in labels:
            if '-' in scene and model in ('pro','lite'):continue
            name=scene.split('-')[0] if model=='visual' else scene
            frames=np.memmap(root/model/(name+'.raw'),'uint8','r').reshape(-1,800,1280,4)
            # Compare *per actual slot*, including changes of scheduler delay.
            # The reference angular velocity is constant until input tick 35.
            first=17 if scene.endswith(('-20','-25')) else 6
            step=.012 if scene.startswith('market90') else .018
            data=[]
            for t in range(first-1,36):
                current=cv.cvtColor(frames[t,:265],cv.COLOR_RGBA2GRAY)
                if t>=first:
                    a,n=measure(previous,current)
                    data.append(a/step)
                    w.writerow([scene,labels[model],t,n,round(a/step,6)])
                previous=current
            d=np.asarray(data)
            print(scene,model,len(d),'min/max/RMS',np.round([d.min(),d.max(),np.mean((d-1)**2)**.5],4),flush=True)
            if model=='new':
                # A different image can still be a freeze or backstep.
                # Steady sweep only. Allow the gradual extra offset on late input.
                assert np.all((d>0)&(d<1.5)),(scene,d)
    f.close()
