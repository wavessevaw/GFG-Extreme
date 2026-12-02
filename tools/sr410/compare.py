"""Replay PG.3 and candidate modules against paired native images."""
import os
import json
import subprocess
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

exe, refs, out, *modules = sys.argv[1:]
out = Path(out)
photos = Image.new("RGB",(1300,810))
for i, name in enumerate(("astronaut.png","coffee.png","chelsea.png","rocket.jpg")):
    with Image.open(Path(refs)/name) as im:
        photos.paste(im.convert("RGB").resize((650,405),Image.Resampling.LANCZOS),
                     (650*(i%2),405*(i//2)))
results = {}
for scene in os.environ.get("SCENES","photos,diagonals,courtyard").split(","):
    errors = [[] for _ in modules]
    flicker = [[] for _ in modules]
    previous = [None]*len(modules)
    for frame in range(5):
        if scene=="photos":
            truth=photos.crop((frame,0,1280+frame,800))
        elif scene=="courtyard":
            def render(w):
                raw=subprocess.check_output([os.environ["COURTYARD"],str(w),str(.03*frame)])
                return Image.frombytes("RGBA",(w,w*5//8),raw)
            truth=render(1280).convert("RGB")
        else:
            y,x=np.mgrid[:800,:1280]
            stripe=np.clip(0.5+3*np.sin((x+y*.6+frame*.4)*.43),0,1)
            truth=Image.fromarray(np.uint8([30,44,150]+stripe[:,:,None]*[205,125,-110]))
        low=truth.resize((1024,640),Image.Resampling.LANCZOS).convert("RGBA")
        if scene=="courtyard":
            low=render(1024)
        views=[truth]
        for i, folder in enumerate(modules):
            raw=subprocess.run([exe,folder],input=low.tobytes(),stdout=subprocess.PIPE,check=True).stdout
            assert len(raw)==1280*800*4,len(raw)
            im=Image.frombytes("RGBA",truth.size,raw).convert("RGB")
            views.append(im)
            err=np.asarray(im,dtype=np.float32)-np.asarray(truth)
            errors[i].append(float(np.mean(err**2)))
            if frame:
                flicker[i].append(float(np.abs(err-previous[i]).mean()))
            previous[i]=err
        if not frame:
            panel=Image.new("RGB",(320*len(views),260))
            for i,im in enumerate(views):
                panel.paste(im.crop((200,100,360,220)).resize((320,240),Image.Resampling.NEAREST),(320*i,20))
                ImageDraw.Draw(panel).text((320*i+4,3),(["Native","PG.3","Ridge 0.0016","4.1.0 test"])[i])
            panel.save(out/(scene+".png"))
    results[scene]=[dict(rgb_psnr_db=float(10*np.log10(255**2/np.mean(e))),delta_error_mae=float(np.mean(f))) for e,f in zip(errors,flicker)]
path=out/"metrics.json"
if path.exists():
    results=json.loads(path.read_text()) | results
path.write_text(json.dumps(results,indent=2)+"\n")
