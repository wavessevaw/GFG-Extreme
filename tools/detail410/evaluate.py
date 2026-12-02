"""Measure fine detail and temporal error in matched 640p/800p sequences."""
import argparse
import json
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

parser=argparse.ArgumentParser()
for name in ("replay","renderer","photos","out"):
    parser.add_argument(name,type=Path)
parser.add_argument("modules",nargs="+",help="label=shader-directory")
parser.add_argument("--doom",type=Path)
args=parser.parse_args()
args.out.mkdir(exist_ok=True,parents=True)
methods=dict(s.split("=",1) for s in args.modules)

def sequence(scene):
    mosaic=Image.new("RGB",(1300,810))
    for k,name in enumerate(("astronaut.png","coffee.png","chelsea.png","rocket.jpg")):
        mosaic.paste(Image.open(args.photos/name).convert("RGB").resize((650,405),Image.Resampling.LANCZOS),(650*(k%2),405*(k//2)))
    for f in range(5):
        if scene=="photos":
            ref=mosaic.crop((f,0,f+1280,800))
            low=ref.resize((1024,640),Image.Resampling.LANCZOS)
        elif scene=="freedoom":
            def tic(w):
                return Image.open(args.doom/f"{w}x{w*5//8}"/f"{f}.png").convert("RGB")
            ref,low=tic(1280),tic(1024)
        else:
            def render(w):
                raw=subprocess.check_output([args.renderer,str(w),str(2.5+.25*f)])
                return Image.frombytes("RGBA",(w,w*5//8),raw).convert("RGB")
            ref,low=render(1280),render(1024)
        yield ref,low.convert("RGBA")

def details(img):
    a=np.asarray(img,dtype=np.float32)
    return a@np.float32([.2125,.7154,.0721])

records={}
for scene in (["freedoom"] if args.doom else ["photos","courtyard"]):
    pairs=list(sequence(scene))
    truth=[r for r,l in pairs]
    views={"Native":truth[0]}
    truth[0].save(args.out/(scene+"-Native.png"))
    records[scene]={}
    for label,folder in methods.items():
        raw=subprocess.check_output([args.replay,folder],input=b"".join(l.tobytes() for r,l in pairs))
        size=1280*800*4
        assert len(raw)==size*len(pairs)
        energies=[]
        errors=[]
        previous=None
        for i,ref in enumerate(truth):
            im=Image.frombytes("RGBA",ref.size,raw[i*size:(i+1)*size]).convert("RGB")
            if not i:
                views[label]=im
                im.save(args.out/(scene+"-"+label+".png"))
            y,t=details(im),details(ref)
            e=y-t
            # 2D central Laplacian samples the highest spatial frequencies.
            lap=4*e[1:-1,1:-1]-e[:-2,1:-1]-e[2:,1:-1]-e[1:-1,:-2]-e[1:-1,2:]
            def energy(a):
                hp=4*a[1:-1,1:-1]-a[:-2,1:-1]-a[2:,1:-1]-a[1:-1,:-2]-a[1:-1,2:]
                return float(np.mean(hp**2))
            energies.append([energy(y),energy(t)])
            errors.append([np.mean(e**2),np.mean(lap**2),np.mean(abs(e-previous)) if i else np.nan])
            previous=e
        mse,detail,temporal=np.nanmean(errors,axis=0)
        records[scene][label]=dict(detail_rms_ratio=float(np.sqrt(np.sum(energies,axis=0)[0]/np.sum(energies,axis=0)[1])),y_psnr_db=float(10*np.log10(65025/mse)),laplacian_rmse=float(np.sqrt(detail)),temporal_mae=float(temporal))
    panel=Image.new("RGB",(len(views)*320,344))
    for i,(label,im) in enumerate(views.items()):
        panel.paste(im.crop((400,240,560,400)).resize((320,320),Image.Resampling.NEAREST),(320*i,24))
        ImageDraw.Draw(panel).text((320*i+4,4),label)
    panel.save(args.out/(scene+".png"))
    (args.out/(scene+".json")).write_text(json.dumps(records[scene],indent=2)+"\n")
    print(scene,records[scene],flush=True)
