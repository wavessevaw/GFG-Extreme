from PIL import Image,ImageDraw
from pathlib import Path
import numpy as np
import subprocess,json,sys
replay,bench,out=sys.argv[1:]
im=Image.new("RGBA",(1280,800),(24,24,24,255))
d=ImageDraw.Draw(im)
d.text((20,30),"KEDAVRA 800p | 0123456789",fill="white",font_size=32)
d.rectangle((300,30,550,240), fill="white")
x=np.array(im)
x[400:,:,:3]=np.clip(128+np.random.default_rng(411).normal(0,2,(400,1280,1)),0,255)
x[600:650,100:220,3]=128
r={}
for flags in (0,1,3):
    raw=subprocess.check_output([replay,bench,str(flags)],input=x.tobytes())
    y=np.frombuffer(raw,np.uint8).reshape(x.shape)
    diff=abs(y.astype(int)-x)
    r[flags]=dict(straight_edge_max=int(diff[100:200,280:320].max()),text_max=int(diff[15:80,:280].max()),alpha_max=int(diff[:,:,3].max()),translucent_max=int(diff[600:650,100:220].max()),flat_max=int(diff[300:390].max()),noise_in=float(x[401:590,:,0].std()),noise_out=float(y[401:590,:,0].std()))
Path(out).write_text(json.dumps(r,indent=2))
