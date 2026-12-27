# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare displayed pixels of both clocks using their real Vulkan modules."""
import csv
import os
from pathlib import Path
import sys
import cv2 as cv
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'eclipse102'))
from replay102 import frames,render
from motion import measure

def assess(root,model,case,writer):
    stem=root/model/case
    data=stem.with_suffix('.log').read_text().splitlines()
    trace=[l.split() for l in data if l.startswith('T ')]
    lead={int(t):float(v) for _,t,v in (l.split() for l in data if l.startswith('LEAD '))}
    out=frames(stem.with_suffix('.raw'))
    scene=case.split('-')[0]
    src=frames(root/'visual'/(scene+'.raw'))
    assert len(trace)==len(out)
    step=.012 if scene=='market90' else .018
    # Keep every startup slot in the CSV. Summarise the same steady intervals
    # as 1.0.2. Compare the entire frame (including brake/reverse) for error.
    start=16 if case.endswith(('-20','-25')) else 5
    steps=[]
    errors=[]
    repeats=0
    for i,(_,t,_,mode,delay,*_) in enumerate(trace):
        assert i==int(t)
        y=cv.cvtColor(out[i],cv.COLOR_RGBA2GRAY)
        ref=cv.cvtColor(src[max(0,i-int(delay))],cv.COLOR_RGBA2GRAY)
        err=float(cv.absdiff(y,ref).mean())
        speed=None
        if i and i<=35:
            speed=measure(prev[:265],y[:265])[0]/step
            if i>start:
                steps.append(speed)
        prev=y
        same=int(i>0 and np.array_equal(out[i],out[i-1]))
        if i>=start:
            errors.append(err)
            repeats+=same
        writer.writerow([model,case,i,mode,delay,lead.get(i,0),speed,err,same])
    d=np.array(steps)
    rms=np.sqrt(np.mean((d-1)**2))
    print(model,case,'min/max/rms, Y MAE, repeats',np.round([d.min(),d.max(),rms,np.mean(errors),repeats],5),flush=True)
    if model=='new':
        assert np.all((d>0)&(d<1.5)), (case,d)
        if '-' not in case:
            assert all(int(r[4])==1 and r[3]==('N' if int(r[1])%2 else 'B') for r in trace[5:])
        elif case.endswith(('uneven','bursts')):
            assert any(r[3]=='P' for r in trace)
    if model=='stick':
        assert len(lead)>=6 and min(lead)>=4 and max(lead)<18 and max(lead.values())<=.20,lead
        assert np.all((d>.65)&(d<1.35)),d
        assert np.array_equal(out[6:18,399:402,639:642],src[6:18,399:402,639:642])
        # Ensure camera displacement reached the image, including a real endpoint.
        plain=frames(root/'new'/'market90.raw')
        for t in (10,11):
            a=cv.cvtColor(plain[t,:265],cv.COLOR_RGBA2GRAY)
            b=cv.cvtColor(out[t,:265],cv.COLOR_RGBA2GRAY)
            assert .04 < measure(a,b)[0]/step < .25
        assert np.array_equal(out[19],plain[19])
    return rms,np.mean(errors)

def main(root):
    os.environ.pop('KFG_REPLAY_PAD',None)
    review=root/'review'
    review.mkdir(exist_ok=True)
    with (review/'frames.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('model scene slot mode delay lead step luma_mae repeat'.split())
        for case in ('market90','market60','market90-uneven','market60-uneven','market90-bursts','market90-20','market90-25'):
            result={}
            for model in ('old','new'):
                render(root,model,case)
                result[model]=assess(root,model,case,writer)
            if case.endswith('uneven'):
                assert all(n<o for n,o in zip(result['new'],result['old'])),result
        pad=root/'right-stick.txt'
        pad.write_text('.8 0 0 0 0 0\n'*18+'0 0 0 0 0 0\n'*54)
        os.environ['KFG_REPLAY_PAD']=str(pad)
        render(root,'stick','market90')
        assess(root,'stick','market90',writer)

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
