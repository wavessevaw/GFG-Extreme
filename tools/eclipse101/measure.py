# SPDX-License-Identifier: GPL-3.0-or-later
"""Temporal residuals on the full displayed viewport, including the stop and reversal."""
import csv
from pathlib import Path
import sys
import numpy as np
from compare import load

def luma(x):
    return sum(c*x[:,:,i].astype(np.float32) for i,c in enumerate((.2126,.7152,.0722)))

def evaluate(root,control,candidate,out):
    with out.open("w",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow("input_fps version slot mode delay mean_abs_error temporal_pulse over32_pct".split())
        for rate in (20,25,30,45):
            data=load(root,rate,control,candidate)
            scores=[]
            for version,folder,frames in zip(('1.0.0','1.0.1'),(control,candidate),data[1:]):
                trace=[x.split() for x in (root/folder/f'market:{rate}.log').read_text().splitlines() if x.startswith('T ')]
                samples=[]
                hist=[]
                for slot in range(16,69):
                    _,t,_,mode,delay,*_=trace[slot]
                    assert int(t)==slot
                    err=luma(frames[slot])-luma(data[0][slot-int(delay)])
                    hist.append(err)
                    if len(hist)==3:
                        pulse=np.abs(hist[1]-.5*(hist[0]+hist[2]))
                        row=(float(np.mean(np.abs(hist[1]))),float(np.mean(pulse)),float(100*np.mean(pulse>32)))
                        samples.append(row)
                        writer.writerow([rate,version,slot-1,trace[slot-1][3],delay,*[round(x,6) for x in row]])
                        hist.pop(0)
                scores.append(np.mean(samples,axis=0))
                print(rate,version,len(samples),*(round(x,4) for x in scores[-1]),flush=True)
            # Guard this specific high-contrast camera regression without
            # requiring any absolute pixel score, particular GPU or device.
            if '--check' in sys.argv:
                assert scores[1][1]<scores[0][1] and scores[1][2]<scores[0][2],(rate,scores)

if __name__=='__main__':
    evaluate(Path(sys.argv[1]),sys.argv[2],sys.argv[3],Path(sys.argv[4]))
