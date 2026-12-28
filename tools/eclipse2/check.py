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
    step=1.08/int(scene[-2:])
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
        if i:
            speed=measure(prev[:265],y[:265])[0]/step
            if start<i<=35:
                steps.append(speed)
            # The first move after a pause used to consume almost
            # the entire reverse displacement on one presentation.
            restart=(case=='market60-25' and 44<=i<=46) or (case=='market90-20' and 45<=i<=54)
            if model=='new' and restart:
                # Compare directly with the native camera over the
                # same display interval, including the first forecast.
                before=cv.cvtColor(src[i-int(delay)-1],cv.COLOR_RGBA2GRAY)
                target=measure(before[:265],ref[:265])[0]/step
                assert target<0 and abs(speed-target)<.30,(case,i,speed,target)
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
        if case in ('market90-34','market60-25'):
            # These *panel*-timed inputs differ from fractional.py.
            # Uneven arrivals alone must not trigger the media clock.
            assert not any(line.startswith('FRACTION ') for line in data)
        if '-' not in case:
            assert all(int(r[4])==1 and r[3]==('N' if int(r[1])%2 else 'B') for r in trace[5:])
        elif case.endswith(('uneven','bursts')):
            assert any(r[3]=='P' for r in trace)
    if model=='stick' and scene=='market60':
        assert not lead,lead
        # The scripted stick releases before the scene slows down.
        # This must not produce an early optical fast/slow pair.
        assert np.all((d>.97)&(d<1.03)),d
        assert np.array_equal(out[18:23],frames(root/'new'/'market60.raw')[18:23])
        assert np.array_equal(out[6:18,399:402,639:642],src[6:18,399:402,639:642])
    if model=='stick' and scene=='market90':
        assert len(lead)>=6 and min(lead)>=4 and max(lead)<18 and max(lead.values())<=.13,lead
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

def contrast(root,model,case,writer):
    # Compare local detail with the real reference for that content
    # time. Exclude the foreground silhouette from the background ROI.
    stem=root/model/case
    data=stem.with_suffix('.log').read_text().splitlines()
    out=frames(stem.with_suffix('.raw'))
    src=frames(root/'visual'/(case+'.raw'))
    if model=='new':
        tests=[line.split() for line in data if line.startswith('ORACLE ')]
        assert tests and float(tests[0][2])==float(tests[0][3])==0
        assert all(0<=float(g)<=float(t)<=1 for _,i,t,g in tests)
        assert any(float(g)>0 for _,i,t,g in tests)
    def energy(img):
        y=cv.cvtColor(img[:265],cv.COLOR_RGBA2GRAY).astype(np.float32)
        h=y-cv.GaussianBlur(y,(7,7),1)
        return cv.boxFilter(h*h,-1,(49,49))
    ratios=[]
    for i in range(5,36):
        a,b=energy(out[i]),energy(src[i-1])
        ratios.append(np.sqrt((a+4)/(b+4)))
    gaps=[]
    for j in range(1,len(ratios)-1,2):
        gap=np.abs(ratios[j]-.5*(ratios[j-1]+ratios[j+1])).mean()
        writer.writerow([model,case,j+5,gap])
        gaps.append(gap)
    print(model,case,'detail phase gap',np.mean(gaps),flush=True)
    return np.mean(gaps)

def main(root):
    os.environ.pop('KFG_REPLAY_PAD',None)
    os.environ['KFG_REPLAY_ORACLE']='1'
    os.environ.pop('KFG_REPLAY_NO_ORACLE',None)
    review=root/'review'
    review.mkdir(exist_ok=True)
    with (review/'frames.csv').open('w',newline='') as f, (review/'detail.csv').open('w',newline='') as g:
        detail=csv.writer(g)
        detail.writerow(['model','scene','slot','phase_gap'])
        writer=csv.writer(f)
        writer.writerow('model scene slot mode delay lead step luma_mae repeat'.split())
        for case in ('market90','market60','market90-uneven','market60-uneven','market90-bursts','market90-20','market90-25','market90-34','market60-25','market60-20'):
            result={}
            for model in ('old','new'):
                render(root,model,case)
                result[model]=assess(root,model,case,writer)
            if '-' not in case:
                before,after=(contrast(root,m,case,detail) for m in ['old','new'])
                assert after<before and result['new'][1]<result['old'][1],result
            if case.endswith('uneven'):
                # Small spatial changes affect the motion estimator. Limit
                # regressions to 0.5% of a display step and 0.05 luma codes.
                assert result['new'][0]<=result['old'][0]+.005,result
                assert result['new'][1]<=result['old'][1]+.05,result
        pad=root/'right-stick.txt'
        pad.write_text('.8 0 0 0 0 0\n'*18+'0 0 0 0 0 0\n'*54)
        os.environ['KFG_REPLAY_PAD']=str(pad)
        for case in ('market90','market60'):
            render(root,'stick',case)
            assess(root,'stick',case,writer)

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
