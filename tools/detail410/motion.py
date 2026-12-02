"""Lossless native-scale crop from the same game ticks at both resolutions."""
import argparse
import json
import os
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

parser=argparse.ArgumentParser()
for name in ("captures","replay","out"):
    parser.add_argument(name,type=Path)
parser.add_argument("modules",nargs="+",help="label=shader-directory")
args=parser.parse_args()
count=24
def read_video(w):
    movie=args.captures/f"{w}x{w*5//8}"/"footage.mkv"
    return subprocess.check_output(["ffmpeg","-v","error","-i",movie,"-vf",
        "select=between(n\\,118\\,164)*not(mod(n\\,2))","-fps_mode","passthrough",
        "-pix_fmt","rgba","-f","rawvideo","pipe:1"])

def frames(raw,w,h):
    size=w*h*4
    assert len(raw)==count*size
    for i in range(count):
        yield Image.frombytes("RGBA",(w,h),raw[i*size:(i+1)*size])

low=read_video(1024)
labels=["Native 800p"]+[m.split("=")[0] for m in args.modules]
panels=[Image.new("RGB",(384*len(labels),280)) for _ in range(count)]
def paste(raw,col):
    for frame,panel in zip(frames(raw,1280,800),panels):
        panel.paste(frame.crop((312,160,696,416)),(384*col,24))
        ImageDraw.Draw(panel).text((384*col+4,4),labels[col])
paste(read_video(1280),0)
timings={}
for i,arg in enumerate(args.modules,1):
    label,folder=arg.split("=",1)
    proc=subprocess.run([args.replay,folder],input=low,capture_output=True,check=True,
                        env=dict(os.environ,SR_TIMING="1"))
    paste(proc.stdout,i)
    times=[float(v) for v in proc.stderr.splitlines()]
    assert len(times)==count
    timings[label]={"ms":times,"median_warm_ms":float(np.median(times[1:]))}
(args.out/"swiftshader.json").write_text(json.dumps(timings,indent=2)+"\n")
panels[0].save(args.out/"motion.webp",save_all=True,append_images=panels[1:],duration=57,loop=0,lossless=True)
