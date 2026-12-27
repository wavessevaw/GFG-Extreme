# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare withheld intermediate frames. No synthetic image enters a history."""
from pathlib import Path
import itertools
import sys
import csv
import cv2 as cv
import numpy as np

def frames(path):
    return np.memmap(path, dtype=np.uint8, mode='r').reshape(-1,800,1280,4)

def score(src, out, word):
    i=0
    k=0
    data=[]
    for gap in itertools.cycle(map(int, word)):
        if i+gap>=len(src):
            break
        prev=0
        for stage in range(1,gap):
            ideal=src[i+stage]
            shown=out[k]
            ref=cv.cvtColor(ideal,cv.COLOR_RGBA2GRAY)
            got=cv.cvtColor(shown,cv.COLOR_RGBA2GRAY)
            delta=got.astype(np.int16)-ref
            error=np.abs(delta)
            detail=cv.Laplacian(got,cv.CV_16S).var()/max(1.,cv.Laplacian(ref,cv.CV_16S).var())
            change=np.abs(delta-prev).mean()
            if stage==gap-1:
                change+=error.mean()
            data.append([i+stage,stage,error.mean(),(error>30).mean()*100,change,detail])
            k+=1
            prev=delta
        i+=gap
    assert k==len(out) and k>0, (len(out),k)
    col=np.array(data)
    return data,[k,col[:,2].mean(),np.percentile(col[:,2],95),col[:,3].mean(),col[:,4].sum()/i,col[:,5].mean()]

if __name__=='__main__':
    cv.setNumThreads(1)
    word=sys.argv[2]
    ref=frames(sys.argv[1])
    for name in sys.argv[3:]:
        data,summary=score(ref,frames(name),word)
        with open(Path(name).with_suffix('.csv'),'w') as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['slot','phase','mae','over30_pct','delta_sum','lap_ratio'])
            w.writerows(data)
        print(Path(name).parent.name,Path(name).stem,*[round(x,5) for x in summary],flush=True)
