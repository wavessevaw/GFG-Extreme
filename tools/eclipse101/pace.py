# SPDX-License-Identifier: GPL-3.0-or-later
"""Check displayed motion on 90 Hz replay, independent of engine FPS counters.
This is an offline image check. A DRM clock is deliberately not simulated.
"""
from pathlib import Path
import csv
import numpy as np
import sys
from replay import frames

def taps(image):
    return image[10::20,10::20,:3]  # 64x40 samples matching the GPU witness

def check(root, model, case):
    folder=root/model
    src=frames(root/'visual'/(case.split(':')[0]+'.raw'))
    values=frames(folder/(case+'.raw'))
    tr=[x.split() for x in (folder/(case+'.log')).read_text().splitlines() if x.startswith('T ')]
    assert len(tr)==len(values)
    arrivals={}
    for row in tr:
        t,j=map(int,row[1:3])
        arrivals.setdefault(j,t)
    for t,row in enumerate(tr):
        if not t:continue
        j=int(row[2])
        m=row[3]
        here=taps(values[t])
        repeated=np.array_equal(here,taps(values[t-1]))
        endpoint=m in ('B','P','S') and any(np.array_equal(here,taps(src[arrivals[z]])) for z in (j-1,j))
        yield [model,case,t,m,int(repeated),int(endpoint)]

def report(root,models,out,strict):
    with out.open("w",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow("version scene slot phase repeat endpoint_copy".split())
        for model in models:
            for case in ('market:20','market:25','market:30','market:45','bank:45','bank:30','orbit:jitter','orbit:late'):
                rows=list(check(root,model,case))
                writer.writerows(rows)
                start,end=(16,34) if case.startswith('market') else (5,len(rows)) if case.startswith('orbit') else (9,36)
                window=[r for r in rows if start<=r[2]<=end]
                assert len(window)==end-start+1
                bad=[r[2] for r in window if r[4] or r[5]]
                print('Image progression',model,case,len(window)-len(bad),'/',len(window),'duplicates or copies',bad,flush=True)
                if strict and model==models[-1]:
                    assert not bad,(case,bad)

if __name__=='__main__':
    report(Path(sys.argv[1]),sys.argv[2:4],Path(sys.argv[4]),'--check' in sys.argv)
