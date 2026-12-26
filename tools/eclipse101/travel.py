# SPDX-License-Identifier: GPL-3.0-or-later
"""Estimate the camera position in each output including the adaptive shutter.
Keep timing explicit. Never infer spatial movement from just an image hash.
"""
import csv
from pathlib import Path
import sys
import numpy as np
from replay import frames
from steadiness import poses


def main(root, versions, dest, strict):
    y,x,grid,bank=poses(root,'orbit',len(frames(root/'visual/orbit.raw')))
    with dest.open('w',newline='') as f:
        out=csv.writer(f,lineterminator="\n")
        out.writerow('version scene slot tl bl tr br position step'.split())
        for version in versions:
            for scene in ('orbit:jitter','orbit:late'):
                prev=None
                steps=[]
                for tick,image in enumerate(frames(root/version/(scene+'.raw'))):
                    # Fit to the rendered pixels of the display image. Search
                    # the same broad range on either side of the target in all versions.
                    lo=max(0,(tick-5)*64)
                    hi=(tick+2)*64
                    error=np.abs(bank[lo:hi]-image[y,x,1]).mean(axis=2)
                    q=grid[lo+error.argmin(axis=0)]
                    position=np.median(q)
                    delta=position-prev if prev is not None else ''
                    out.writerow([version,scene,tick,*q,position,delta])
                    if tick>5:
                        steps.append(delta)
                    prev=position
                v=np.array(steps)
                print(version,scene,len(v),'nonforward',sum(v<=0),
                      'min',min(v),'max',max(v),'RMS',round(float(np.sqrt(((v-1)**2).mean())),5))
                if strict and version==versions[-1]:
                    # Constant-speed orbit only. A 1.5-slot catch-up or a
                    # stall is a failure even if every image had new pixels.
                    assert len(v)>=20 and np.all((v>0)&(v<1.5)),(scene,v)


if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2:4],Path(sys.argv[4]),'--check' in sys.argv)
