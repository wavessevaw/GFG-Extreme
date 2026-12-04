"""Generate deterministic subpixel motion, diagonal geometry, grass silhouettes and a fixed HUD."""
import json
from pathlib import Path
import subprocess as sp
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
b,out=map(Path,sys.argv[1:])
scale=2
world=Image.new("RGB",(2580,1600),(48,57,51))
draw=ImageDraw.Draw(world)
rng=np.random.default_rng(411)
for i in range(5000):
    x,y=rng.integers(0,2580),rng.integers(510,1600)
    v=int(rng.integers(70,170))
    draw.line((int(x),int(y),int(x+rng.integers(-19,20)),int(y-rng.integers(9,110))), fill=(v//2,v,v//3), width=int(rng.integers(1,5)))
for i in range(70):
    x=i*45
    draw.line((x-180,0,x+240,500),fill=(196,191,165),width=(i%3)+1)
frames=[]; native=[]
for tick in range(5):
    im=world.crop((tick,0,tick+2560,1600))
    d=ImageDraw.Draw(im)
    d.rectangle((240,154,2080,352), fill=(31,36,47))
    font=ImageFont.truetype("DejaVuSans.ttf",32)
    d.text((272,191),"KEDAVRA    30 / 90     Station 08    |    RPM 7240",font=font,fill=(216,225,230),stroke_width=0)
    d.line((272,251,1817,251),fill=(112,197,245),width=2)
    native.append(np.asarray(im.resize((1280,800),Image.Resampling.BOX), dtype=np.float32))
    frames.append(im.resize((1024,640),Image.Resampling.BOX).convert("RGBA").tobytes())
truth=np.stack(native)
results={}
panel=Image.new('RGB',(960,520))
for i,(scene,y) in enumerate([('text',75),('grass',455)]):
    panel.paste(Image.fromarray(native[0].astype(np.uint8)).crop((125,y,445,y+245)),(0,20+i*245))
for n,(mode,flags) in enumerate([('audit2',['--audit-reference']),('sep6',[])]):
    r=sp.run([b/'kfg_stacktest',b,*flags],input=b''.join(frames),capture_output=True,check=True)
    pixels=np.frombuffer(r.stdout,np.uint8).reshape((5,800,1280,4))
    error=pixels[:,:,:,:3].astype(np.float32)-truth
    results[mode]={}
    for key,roi in [('text',(slice(72,180),slice(115,1045))),('diagonals',(slice(0,70),slice(0,1280))),('grass',(slice(260,800),slice(0,1280)))]:
        region=error[:,roi[0],roi[1],:]
        results[mode][key]={'psnr_db':float(10*np.log10(255**2/(region**2).mean())),
                              'temporal_error_codes': float(np.abs(np.diff(region,axis=0)).mean())}
    for i,y in enumerate((75,455)):
        panel.paste(Image.fromarray(pixels[0]).crop((125,y,445,y+245)),(320*(n+1),20+i*245))
d=ImageDraw.Draw(panel)
for i,t in enumerate(('Native','Audit.2 full stack','Sep6 full stack')): d.text((320*i+4,2),t)
panel.save(out/'chart.png')
(out/'chart.json').write_text(json.dumps(results,indent=2)+'\n')
