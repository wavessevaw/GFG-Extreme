# SPDX-License-Identifier: GPL-3.0-or-later
"""Full viewport, same-time luma residuals and exact image repeats."""
from pathlib import Path
import csv
import sys
import cv2 as cv
import numpy as np
from replay102 import frames

cv.setNumThreads(1)
root=Path(sys.argv[1])
control={'pro':'Pro 4.1.1','lite':'Lite 4.1.2','old':'Eclipse 1.0.1','new':'Eclipse 1.0.2'}
cases=['market90','market60','market90-uneven','market60-uneven','market90-20','market90-25']
gameplay='--recordings' in sys.argv
if gameplay:
    cases=['play90','playB90']
budget='--budget' in sys.argv
if budget:
    control={'base':'1.0.2 fallback','new':'1.0.2 headroom'}
    if not gameplay:cases=['market90','market60']
dest=root/'review'
dest.mkdir(exist_ok=True)
def score(scene,model,writer):
    src=frames(root/'visual'/(scene.split('-')[0]+'.raw'))
    path=root/model/(scene+'.raw')
    out=frames(path)
    trace=[l.split() for l in path.with_suffix('.log').read_text().splitlines() if l.startswith('T ')]
    if not trace:
        assert model in ('pro','lite')
        trace=[('T',str(i),'','B' if i%2==0 else 'N','1') for i in range(len(out))]
    assert len(trace)==len(out)
    # First three inputs are needed to seed a complete history. Include
    # every slot after startup, including real images, holds and reversals.
    start=16 if scene.endswith(('-20','-25')) else 5
    def y(image):
        return cv.cvtColor(image,cv.COLOR_RGBA2GRAY)
    data=[]
    for i in range(start-1,len(out)):
        _,t,_,mode,delay,*_=trace[i]
        assert int(t)==i
        ideal=i-int(delay)
        ref=y(src[ideal])
        shown=y(out[i])
        err=shown.astype('i2')-ref
        if i>=start:
            # Consecutive error, not the difference between moving images.
            values=(np.abs(err).mean(),np.abs(err-prev).mean(),100*(np.abs(err)>30).mean(),
                    cv.Laplacian(shown,cv.CV_16S).var()/max(1.,cv.Laplacian(ref,cv.CV_16S).var()),
                    int(np.array_equal(out[i],out[i-1])),int(mode=='P'))
            data.append(values)
            writer.writerow([scene,control[model],i,mode,delay,*[round(x,6) for x in values]])
        prev=err
    a=np.asarray(data)
    return [len(a),*a[:,:4].mean(0),*a[:,4:].sum(0).astype(int)]

stem='recordings' if gameplay else 'turns'
if budget:stem+='-budget'
with (dest/(stem+'.csv')).open('w',newline='') as f,(dest/(stem+'-summary.csv')).open('w',newline='') as o:
    writer=csv.writer(f,lineterminator='\n')
    summary=csv.writer(o,lineterminator='\n')
    headers='mae delta_error over30_pct lap_var_ratio repeats projections'.split()
    writer.writerow(['scene','model','slot','path','delay',*headers])
    summary.writerow(['scene','model','slots',*headers])
    for scene in cases:
        results={}
        for model in (['old','new'] if '-' in scene else control):
            row=score(scene,model,writer)
            results[model]=row
            entry=[scene,control[model],*[round(v,5) for v in row]]
            print(*entry,flush=True)
            summary.writerow(entry)
        if gameplay or budget:continue
        if '-' not in scene:
            assert results['new'][5]==0
            for other in ('pro','lite','old'):
                assert results['new'][1]<results[other][1] and results['new'][2]<results[other][2]
        if scene.endswith('uneven'):
            assert results['new'][5]<results['old'][5] and results['new'][6]>0
            line=(root/'new'/(scene+'.log')).read_text().splitlines()
            assert any(x.startswith('T 9 3 P ') for x in line)
