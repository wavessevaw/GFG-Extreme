# SPDX-License-Identifier: GPL-3.0-or-later
from replay102 import frames
import numpy as np, cv2 as cv, sys, csv
from pathlib import Path
cv.setNumThreads(1)
def y(x):return cv.cvtColor(x,cv.COLOR_RGBA2GRAY)
def examine(k,models):
    scene=k.split('-')[0]
    masks=np.memmap('visual/'+scene+'.alpha',dtype='uint8',mode='r').reshape(-1,800,1280)
    ref=frames('visual/'+scene+'.raw')
    actor=scene.startswith('fast')
    for model in models:
        rgb=frames(model+'/'+k+'.raw')
        pts=[]
        for line in open(model+'/'+k+'.log'):
            if not line.startswith('T '):continue
            _,t,i,phase,lag,*_=line.split()
            t=int(t)
            if t<6:continue
            n=t-int(lag);mask=(masks[n]>190).astype('uint8')
            e=cv.absdiff(y(ref[n]),y(rgb[t]))
            edge=cv.erode(mask,np.ones((11,11),'uint8'))!=mask
            outer=mask!=cv.dilate(mask,np.ones((11,11),'uint8'))
            sx,sy=(470,373) if actor else (712,444) if 'pistol' in k else (692,432)
            roi=np.s_[sy-42:sy+24,sx-33:sx+31]
            sight=e[roi][mask[roi]>0]
            palm=np.s_[573:746,640:976]
            hand=e[palm][mask[palm]>0]
            pts.append([t,n,phase,e.mean(),e[edge].mean(),e[outer].mean(),sight.mean(),hand.mean() if len(hand) else 0.,(e[edge]>50).mean()*100])
        with open(model+'/'+k+'.regions.csv','w') as f:
            w=csv.writer(f);w.writerow(('slot','native','mode','full','inner','outer','head_or_sight','hand','broken_inner_pct'));w.writerows(pts)
        vals=np.array([p[3:] for p in pts if p[2] in 'BPS'])
        print(k,model,len(vals),vals.mean(axis=0).round(3))
if __name__=='__main__':
    for k in sys.argv[1:]:examine(k,['base','candidate'])
