# SPDX-License-Identifier: GPL-3.0-or-later
"""One sample per output slot, rendered from the raw Vulkan readbacks."""
import itertools
from pathlib import Path
import subprocess as sp
import sys
import numpy as np
from PIL import Image, ImageFont, ImageDraw
from score import frames

work=Path(sys.argv[1])
dest=work/'review'
dest.mkdir(exist_ok=True)
width,height=1680,650
bg='#101317'
def font(size,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
title,small,head,tag=font(26,True),font(19),font(20,True),font(17,True)
def clip(hz,word,rate,label,left,top,poster):
    src=frames(work/'visual'/f'market{hz}.raw')
    old,new=[frames(work/m/f'market{hz}-{word}.raw') for m in ['old','new']]
    slots=[0]
    for n in itertools.cycle(map(int,word)):
        if slots[-1]+n>=len(src):break
        slots.append(slots[-1]+n)
    assert len(new)==len(old)==slots[-1]+1-len(slots)
    sheet=Image.new('RGB',(width,height),bg)
    pen=ImageDraw.Draw(sheet)
    pen.text((16,12),'GFG EXTREME   /   PRO     +     '+label,font=title,fill='#ff804a')
    pen.text((width-16,16),rate+'     •     1280 × 800     •     Software Vulkan',font=small,fill='#d1dae4',anchor='ra')
    for j,(txt,color) in enumerate([('Reference','#9ee4c8'),('Pro 4.1.1','#c4cfde'),('Pro 4.1.2','#ff9156')]):
        pen.text((j*560+16,59),txt,font=head,fill=color)
    pen.text((width-16,603),'Synthetic scene   /   1:1 crops   /   15 slots per second   /   No device timing',font=small,fill='#acbaca',anchor='ra')
    k=0
    for i in range(slots[-1]+1):
        output=sheet.copy()
        p=ImageDraw.Draw(output)
        real=i in slots
        images=[src[i],src[i] if real else old[k],src[i] if real else new[k]]
        for j,im in enumerate(images):
            output.paste(Image.fromarray(np.ascontiguousarray(im[top:top+484,left:left+556,:3])),(560*j+2,95))
        p.text((16,603),f'{i:02}  /  {slots[-1]:02}     '+('REAL INPUT' if real else 'INTERPOLATED'),font=tag,
               fill='#9ee4c8' if real else '#ff9156')
        p.rectangle((0,height-5,round(width*(i+1)/(slots[-1]+1)),height-1),fill='#ff804a')
        if not real:k+=1
        if poster and poster[0]==i:output.save(dest/poster[1])
        encoder.stdin.write(output.tobytes())

with sp.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24',
               '-s',f'{width}x{height}','-r','15','-i','-','-an','-vcodec','libx264','-threads','2',
               '-preset','veryfast','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',
               dest/'Pro-4.1.2-turns.mp4'],stdin=sp.PIPE) as encoder:
    clip(90,'2','45 → 90  /  ×2','Repeating detail',724,90,(19,'detail.png'))
    clip(90,'3','30 → 90  /  ×3','Foreground and aim point',220,250,(19,'aim.png'))
    clip(60,'2','30 → 60  /  ×2','Display edge',724,90,(17,'lcd.png'))
    clip(90,'43434','25 → 90  /  irregular input','Stop and restart',352,180,(42,'restart.png'))
    clip(90,'54','20 → 90  /  stress replay','Abrupt turn',0,166,(35,'stress.png'))
    encoder.stdin.close()
    if encoder.wait():raise SystemExit('Video encoding failed')
