# SPDX-License-Identifier: GPL-3.0-or-later
"""Independent source and display clocks. Supply the market renderer and
two offline Vulkan trace directories containing their own SPIR-V files."""
import argparse
import csv
import os
from pathlib import Path
import subprocess as sp
import sys
import cv2 as cv
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'eclipse102'))
from motion import measure

def replay(folder, real, hz, rate, writer, tag):
    ticks=np.ceil(np.arange(len(real))*hz/rate-1e-6).astype(int).tolist()
    env={**os.environ,'KFG_REPLAY_PRESENT':'1','KFG_REPLAY_HZ':str(hz),
         'KFG_REPLAY_SPARE':'1','KFG_REPLAY_ORACLE':'1'}
    env.pop('KFG_REPLAY_PAD',None)
    env.pop('KFG_REPLAY_NO_ORACLE',None)
    proc=sp.run([folder/'trace',folder,str(hz//2),*map(str,ticks)],
                input=real.tobytes(),capture_output=True,check=True,env=env)
    lines=proc.stderr.decode().splitlines()
    def indices(name):
        return {int(x.split()[1]) for x in lines if x.startswith(name+' ')}
    filtered,corrected=indices('E'),indices('FRACTION')
    stream=iter(np.frombuffer(proc.stdout,np.uint8).reshape((-1,800,1280,4)))
    prev=real[0]
    speeds=[]
    last=-1
    for line in lines:
        if not line.startswith('T '):continue
        _,tick,index,mode,*_=line.split()
        t,j=int(tick),int(index)
        assert t==last+1
        last=t
        if t in filtered or mode in ('B','S','P'):now=next(stream)
        elif mode=='N':now=real[j]
        elif mode=='C':now=real[j-1]
        else:
            assert mode=='R'
            now=prev
        d=None
        if t:
            d=measure(*[cv.cvtColor(p[:265],cv.COLOR_RGBA2GRAY) for p in (prev,now)])[0]*hz/1.08
            if t>=ticks[4]:speeds.append(d)
        writer.writerow([tag,hz,rate,t,j,mode,int(t in corrected),d])
        prev=now
    assert last==ticks[-1] and next(stream,None) is None
    d=np.array(speeds)
    if not np.isfinite(d).all():
        raise ValueError(f'Invalid image tracking at {rate} Hz on {hz} Hz')
    error=np.mean((d-1)**2)**.5
    print(tag,hz,rate,'min/max/RMS/frozen/reverse',np.round([d.min(),d.max(),
          error,(abs(d)<.1).sum(),(d<-.1).sum()],5),flush=True)
    return error,d

def main():
    parser=argparse.ArgumentParser()
    for name in ('market','control','candidate','csv'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--cases',nargs='+',default=['60/25','90/34','90/41','90/25','60/29','90/44'])
    parser.add_argument('--verify',action='store_true',
                        help='Require no near-stalls or reversals in the constant-speed section and no RMS regression')
    args=parser.parse_args()
    cv.setNumThreads(1)
    with args.csv.open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['model','hz','fps','slot','source','mode','aligned','angular_step'])
        for key in args.cases:
            hz,rate=key.split('/')
            hz,rate=int(hz),float(rate)
            # Do NOT use real[ticks] here. The camera advances by a fixed
            # angle per real image even as the tick spacing alternates.
            src=sp.check_output([args.market.resolve(),'24',str(1.08/rate)])
            real=np.frombuffer(src,np.uint8).reshape(24,800,1280,4)
            before,_=replay(args.control.resolve(),real,hz,rate,writer,'control')
            after,steps=replay(args.candidate.resolve(),real,hz,rate,writer,'candidate')
            f.flush()
            if args.verify:
                assert steps.min()>.10 and after<=before+1.e-5,(key,before,after,steps.min())

if __name__=='__main__':main()
