"""Lossless side-by-side of independently rendered game ticks, including both switches."""
import argparse
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image,ImageDraw
import json

p=argparse.ArgumentParser()
for name in ('capture','replay','bench','render','spv','out','temp'):p.add_argument(name,type=Path)
p.add_argument("--native-replay", type=Path, help="Execute terminal Blade with SR and Focus flags")
a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=True)
a.temp.mkdir(parents=True,exist_ok=True)
count=24
def read(w):
    movie=a.capture/f"{w}x{w*5//8}"/"footage.mkv"
    return subprocess.check_output(['ffmpeg','-v','error','-i',movie,'-vf',
      'select=between(n\\,76\\,122)*not(mod(n\\,2))','-fps_mode','passthrough',
      '-pix_fmt','rgba','-f','rawvideo','pipe:1'])
low,reference=read(1024),read(1280)
def frames(raw,w):
    n=w*(w*5//8)*4
    assert len(raw)==count*n
    for i in range(count): yield raw[i*n:(i+1)*n]
def sr(raw):
    return subprocess.check_output([a.replay,a.bench],input=raw)
def focus(raw):
    manifest=a.temp/'jobs'
    rows=[]
    for i,data in enumerate(frames(raw,1280)):
        src=a.temp/f'{i}.src';dst=a.temp/f'{i}.dst'
        src.write_bytes(data);rows.append(f'1280 800 detail=1 {src} {dst} 1')
    manifest.write_text('\n'.join(rows)+'\n')
    subprocess.run([a.bench/'kfg_posttest','--spv',a.bench,'--batch',manifest],stdout=subprocess.DEVNULL,check=True)
    return b''.join((a.temp/f'{i}.dst').read_bytes() for i in range(count))
plain=sr(low)
focused=focus(plain)
if a.native_replay:
    final=subprocess.check_output([a.native_replay,a.bench,'3'],input=focused)
    name='SR + Focus + Blade'
else:
    processed=b''.join(subprocess.check_output([a.render,a.bench,a.spv,'1024','640'],input=x) for x in frames(low,1024))
    final=focus(sr(processed))
    name='Blade + SR + Focus'
series=[reference,plain,focused,final]
labels=['Native 800p','SR','SR + Focus',name]
panels=[]; metrics={};prev={}
for group in zip(*(frames(v,1280) for v in series)):
    panel=Image.new('RGB',(4*270,232))
    for j,(label,raw) in enumerate(zip(labels,group)):
        im=Image.frombytes('RGBA',(1280,800),raw)
        panel.paste(im.crop((400,240,670,448)),(270*j,24))
        ImageDraw.Draw(panel).text((270*j+3,4),label)
        y=np.asarray(im,dtype=np.float32)[:,:,:3]@np.float32([.2126,.7152,.0722])
        if j==0: truth=y
        e=y-truth
        hp=4*e[1:-1,1:-1]-e[:-2,1:-1]-e[2:,1:-1]-e[1:-1,:-2]-e[1:-1,2:]
        metrics.setdefault(label,[]).append([float(np.mean(hp**2)),float(np.mean(abs(e-prev[label]))) if label in prev else np.nan])
        prev[label]=e
    panels.append(panel)
panels[0].save(a.out/'motion.webp',save_all=True,append_images=panels[1:],duration=57,loop=0,lossless=True)
summary={}
for label,v in metrics.items():
    mse,temporal=np.nanmean(v,axis=0)
    summary[label]=dict(high_band_rmse=float(np.sqrt(mse)),temporal_mae=float(temporal))
(a.out/'motion.json').write_text(json.dumps(summary,indent=2))
