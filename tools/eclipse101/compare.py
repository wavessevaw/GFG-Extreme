# SPDX-License-Identifier: GPL-3.0-or-later
"""Lossless still and 90 Hz movie of identical, native-scale viewport crops."""
from pathlib import Path
import subprocess as sp
import sys
import numpy as np
from replay import frames

W,H=416,676
TOP=104
def banner(rate,speed):
    cmd=f"color=c=0x100F1D:s={3*W}x{TOP}:d=1,format=rgba"
    def label(text,x,y,size,color,bold=False):
        weight="-Bold" if bold else ""
        font="/usr/share/fonts/truetype/dejavu/DejaVuSans"+weight+".ttf"
        return f",drawtext=fontfile={font}:text='{text}':x={x}:y={y}:fontsize={size}:fontcolor=0x{color}"
    cmd+=label("GFG   /   ECLIPSE      +      CAMERA TURN",16,16,16,"C1A1FF",True)
    cmd+=label(f"1280 x 800     /     {rate} FPS input     /     {speed}     /     software Vulkan",552,16,17,"C9C8D9")
    for k,(name,color) in enumerate(zip(("Native 90 reference","Eclipse 1.0.0","Eclipse 1.0.1"),("91DCC4","BCBECE","C4A5FF"))):
        cmd+=label(name,k*W+16,54,27,"F8F8FF",True)
        cmd+=f",drawbox=x={k*W}:y={TOP-5}:w={W}:h=5:c=0x{color}:t=fill"
    return sp.check_output(['ffmpeg','-loglevel','error','-f','lavfi','-i',cmd,'-frames:v','1','-pix_fmt','rgba','-f','rawvideo','-'])

def load(root,rate,control,candidate):
    src=frames(root/'visual'/'market.raw')
    data=[src]
    for folder in (control,candidate):
        stem=root/folder/('market:'+str(rate))
        data.append(frames(stem.with_suffix('.raw')))
        trace=[x.split() for x in stem.with_suffix('.log').read_text().splitlines() if x.startswith('T ')]
        assert len(trace)==len(data[-1])
        assert all(int(x[1])==i and int(x[4])==(1 if rate==45 else 2) for i,x in enumerate(trace) if 16<=i<=68)
    return data

def row(data,rate,tick,x,y):
    idx=tick-(1 if rate==45 else 2)
    return np.concatenate([a[idx if k==0 else tick,y:y+H,x:x+W] for k,a in enumerate(data)],axis=1).tobytes()

def main(root,control,candidate,out):
    out.mkdir(exist_ok=True,parents=True)
    data={n:load(root,n,control,candidate) for n in (20,25,30,45)}
    ff=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size',f'{3*W}x{TOP+H}','-framerate','90','-i','-']
    for name,n,i,x,y in [('market',20,18,238,60),('border',20,23,864,0),('reversal',25,52,710,0),('wire',45,20,864,0)]:
        sp.run(ff+['-frames:v','1','-pix_fmt','rgb24',str(out/(name+'.png'))],
               input=banner(n,'slot '+str(i))+row(data[n],n,i,x,y),check=True)
    # Each slot is encoded once. The second pass holds each sample
    # for eight refresh intervals via its timestamp. No extra interpolation.
    pts="setpts='477*floor(N/106)+min(mod(N,106),53)+8*max(0,mod(N,106)-53)'"
    movie=sp.Popen(ff+['-an','-vf',pts,'-fps_mode','vfr','-vcodec','libx264','-preset','fast','-threads','2','-crf','15','-pix_fmt','yuv420p',
                       '-movflags','+faststart',str(root/'Eclipse-1.0.1-turns.mp4')],stdin=sp.PIPE)
    with movie.stdin as dest:
        for n,x,y in [(45,864,0),(30,216,54),(25,630,74),(20,864,0),(20,238,60)]:
            for repeat in (1,8):
                head=banner(n,'real time' if repeat==1 else '1/8 speed')
                for i in range(16,69):
                    blob=head+row(data[n],n,i,x,y)
                    dest.write(blob)
        # One more 53-slot segment. Keep a fixed one-slot reference even
        # through a delay change so that the added latency remains visible.
        for repeat in (1,8):
            for case,label,x,y,ticks in [('bank:45',45,202,34,range(8,39)),
                                         ('orbit:jitter','Variable',60,68,range(4,26))]:
                ref=frames(root/'visual'/(case.split(':')[0]+'.raw'))
                cols=[ref]+[frames(root/model/(case+'.raw')) for model in (control,candidate)]
                head=banner(label,'real time' if repeat==1 else '1/8 speed')
                if label==45 and repeat==1:
                    sp.run(ff+['-frames:v','1','-pix_fmt','rgb24',str(out/'forest.png')],
                           input=banner(label,'slot 16')+row(cols,45,16,x,y),check=True)
                for i in ticks:
                    dest.write(head+row(cols,45,i,x,y))
    assert movie.wait()==0

if __name__=='__main__':
    main(Path(sys.argv[1]),sys.argv[2],sys.argv[3],Path(sys.argv[4]))
