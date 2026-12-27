# SPDX-License-Identifier: GPL-3.0-or-later
"""Render check.py outputs side by side. No optical resampling or frame blending."""
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'eclipse102'))
from replay102 import frames

def font(size,bold=False):
    return ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
title=font(36,True)
body=font(25)
note=font(21)
small=font(19,True)
colors=['#BCD3E4','#FFD6A0','#CAAEFF']
modes={'B':'Interpolation','S':'Interpolation','N':'Real frame','R':'Hold','P':'Projection','C':'Carried frame'}
root=Path(sys.argv[1]).resolve()
cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-','-an','-vcodec','libx264','-preset','veryfast','-threads','3','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[2]]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    for hz,x,slow,subject in ((90,328,6,'Camera turn'),(60,328,6,'Camera turn'),(90,656,12,'Right edge')):
        scene='market'+str(hz)
        case=scene+'-uneven'
        ref=frames(root/'visual'/(scene+'.raw'))
        data=[frames(root/v/(case+'.raw')) for v in ['old','new']]
        logs=[[l.split() for l in (root/v/(case+'.log')).read_text().splitlines() if l.startswith('T ')] for v in ['old','new']]
        assert len(logs[0])==len(logs[1])==47
        for t in range(47):
            image=Image.new('RGB',(1920,1080),'#10101A')
            d=ImageDraw.Draw(image)
            d.text((16,16),f'ECLIPSE    /    {subject}',font=title,fill='#F8F8FF')
            d.text((1900,37),f'{hz} Hz     /     {slow}× slow motion     /     slot {t:02d} of 46',font=body,fill='#E2DCFF',anchor='rm')
            for j,label in enumerate(['Reference','Eclipse 1.0.2','Eclipse 2.0 beta']):
                left=12+j*636
                if j==0:
                    path=ref[max(t-1,0)]
                    mode='1 tick offset'
                else:
                    path=data[j-1][t]
                    row=logs[j-1][t]
                    mode=modes[row[3]]+'   /   '+row[4]+'t'
                d.text((left+9,86),label,font=body,fill=colors[j])
                d.text((left+615,102),mode,font=note,fill='#D1D1DE',anchor='rm')
                image.paste(Image.fromarray(path[:,x:x+624,:3]),(left,130))
            d.text((14,958),'GAME FRAME ARRIVALS',font=small,fill='#DBD6EA')
            for k,row in enumerate(logs[0]):
                arrived=k==0 or row[2]!=logs[0][k-1][2]
                u=308+34*k
                d.rounded_rectangle((u,956,u+23,982),4,fill='#9C85E7' if arrived else '#303141')
                if k==t:d.rectangle((u-2,951,u+25,987),outline='white',width=3)
            d.text((14,1018),'1280 × 800  /  1:1 crop      •      Same irregular input for both versions      •      Synthetic scene, software Vulkan      •      No playback interpolation',font=note,fill='#BCBCCC')
            buf=image.tobytes()
            for _ in range(30*slow//hz):
                proc.stdin.write(buf)
    proc.stdin.close()
    if proc.wait():raise SystemExit(proc.returncode)
