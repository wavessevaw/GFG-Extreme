"""SDR edge, text and weak-noise controls for the compiled 640p effect."""
import os, subprocess, sys, json
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
renderer,bench,spv,out=map(Path,sys.argv[1:])
im=Image.new("RGBA",(1024,640),(24,24,24,255))
d=ImageDraw.Draw(im)
d.text((20,30),"KEDAVRA 800p | 0123456789",fill="white",font_size=32)
d.rectangle((256,30,490,240), fill="white")
x=np.array(im)
x[320:,:,:3]=np.clip(128+np.random.default_rng(411).normal(0,2,(320,1024,1)),0,255)
raw=subprocess.check_output([renderer,bench,spv,"1024","640"],input=x.tobytes())
y=np.frombuffer(raw,np.uint8).reshape(x.shape)
diff=abs(y.astype(int)-x)
r=dict(straight_edge_max_change=int(diff[100:200,240:280].max()),text_max_change=int(diff[15:80,:240].max()),
       noise_std_input=float(x[325:,:,0].std()),noise_std_output=float(y[325:,:,0].std()))
out.write_text(json.dumps(r,indent=2))
