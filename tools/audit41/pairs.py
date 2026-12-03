"""Measure warp fallback on continuous composite motion, controls and recorded game pairs."""
from PIL import Image
import numpy as np
from pathlib import Path
import subprocess as sp,sys
runner,old,new,inputs=map(Path,sys.argv[1:])
def load(scene,i):
    return np.array(Image.open(inputs/scene/"640p"/f"{i}.png").convert("RGBA").resize((320,200)))
pairs=[]
for scene in ("game","holdout"):
    for i in range(4): pairs.append((scene+str(i),load(scene,i),load(scene,i+1)))
a=load("lab",0)
for fraction in (.25,.4,.5,.6,.7,.8):
    # Newly revealed foreground over a background that continues to pan.
    b=np.roll(a,12,axis=1); h=int(200*fraction)
    b[:h]=load("game",0)[:h]
    pairs.append((f"occlusion-{fraction}",a,b))
# Bright billboard entering a camera pan: an uncontrolled cut-like region
# alongside spatially continuous motion, then a full-screen flash control.
for h in (80,100,120,140,160,200):
    b=np.roll(a,12,axis=1)
    b[:h,:,:3]=240
    pairs.append((f"bright-occluder-{h}",a,b))
# Hold the camera pan in the lower half while the upper half crosses
# a high-contrast region with little common content (tunnel mouth).
for h in (65,85,105,125,145):
    dark=a.copy(); dark[:h,:,:3]//=5
    bright=np.roll(a,12,axis=1); bright[:h,:,:3]=200+bright[:h,:,:3]//5
    pairs.append((f"tunnel-{h}",dark,bright))
pairs.append(("unrelated-cut",a,load("game",0)))
data=b"".join(a.tobytes()+b.tobytes() for _,a,b in pairs)
for name,bench in (("before",old),("after",new)):
    log=sp.check_output([runner,bench],input=data).decode().splitlines()
    for (scene,_,_),line in zip(pairs,log,strict=True):print(name,scene,line)
