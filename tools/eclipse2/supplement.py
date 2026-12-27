# SPDX-License-Identifier: GPL-3.0-or-later
"""After check.py, extend the display sweep to 80 Hz and to a 30 Hz game."""
from pathlib import Path
import csv
import subprocess
import sys
import cv2 as cv
import numpy as np
from check import frames,measure,render,assess

def brake(root):
    # Compare brake and reversal to the *same* playing clock. A changing
    # delay must count as a visible difference here, not be aligned away.
    with (root/'review'/'brake.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['hz','model','slot','step'])
        for hz in (90,60):
            for m in ['visual','old','new']:
                name='market'+str(hz)+('' if m=='visual' else '-uneven')+'.raw'
                x=frames(root/m/name)
                y=[cv.cvtColor(p[:265],cv.COLOR_RGBA2GRAY) for p in (x[33:46] if m=='visual' else x[34:47])]
                d=np.array([measure(a,b)[0]*hz/1.08 for a,b in zip(y,y[1:])])
                print(hz,m,'35..46',np.round(d,4),flush=True)
                for i,s in enumerate(d,35):
                    writer.writerow([hz,m,i,s])
                if m=='new':
                    assert np.all(np.abs(d[2:9])<.10) and np.all(d[9:]<-.65)

def main(root):
    brake(root)
    with (root/'visual'/'market80.raw').open('wb') as f:
        subprocess.run([root/'market','48','.0135'],stdout=f,check=True)
    with (root/'review'/'more.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('model scene slot mode delay lead step luma_mae repeat'.split())
        for scene in ['market80','market80-uneven','market90-30']:
            for model in ['old','new']:
                render(root,model,scene)
                assess(root,model,scene,writer)

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
