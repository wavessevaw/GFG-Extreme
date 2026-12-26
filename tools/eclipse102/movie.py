# SPDX-License-Identifier: GPL-3.0-or-later
"""One movie sample per presentation slot, using unscaled pixel crops."""
from pathlib import Path
import subprocess as sp
import sys
import numpy as np
from PIL import Image,ImageFont,ImageDraw
from replay102 import frames

root=Path(sys.argv[1])
dest=root/'review'
dest.mkdir(exist_ok=True)
W,H=1680,760
TOP,HEIGHT=112,584
def font(n,bold=False):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',n)
big,small,bold,caption=font(27,True),font(20),font(17,True),font(19)
models={'native':('Native reference','#67e3be'),'pro':('Pro 4.1.1','#ff967d'),
        'lite':('Lite 4.1.2','#7ec6ff'),'old':('Eclipse 1.0.1','#ccbbef'),'new':('Eclipse 1.0.2','#b58aff')}
states={'B':'Interpolation','S':'Interpolation','P':'Projection','N':'Source','C':'Source','R':'Repeat'}
def clip(case,title,x,start,end,poster=None):
    hz=int(case.split('-')[0][-2:])
    timing='-' in case
    names=list(models) if '-' not in case else ['native','old','new']
    w=W//len(names)
    assert x+w<=1280
    views={k:frames(root/k/(case+'.raw')) for k in names[1:]}
    views['native']=frames(root/'visual'/(case.split('-')[0]+'.raw'))
    trace={m:[line.split() for line in (root/m/(case+'.log')).read_text().splitlines() if line.startswith('T ')] for m in ['old','new']}
    offset=2 if case.endswith(('-20','-25')) else 1
    base=Image.new('RGB',(W,H),'#100e1d')
    draw=ImageDraw.Draw(base)
    draw.text((20,13),'GFG   /   ECLIPSE     •     '+title,'#dcc9ff',font=bold)
    draw.text((W-20,13),f'1280 × 800    /    software Vulkan    /    {hz} Hz grid at 15 slots per second',font=caption,fill='#c7c3d7',anchor='ra')
    for col,name in enumerate(names):
        label,color=models[name]
        draw.text((col*w+20,55),label,font=big,fill='#fbfaff')
        draw.rectangle((col*w,TOP-5,(col+1)*w-1,TOP-1),fill=color)
    for t in range(start,end):
        result=base.copy()
        draw=ImageDraw.Draw(result)
        for col,name in enumerate(names):
            i=t-offset if name=='native' else t
            region=views[name][i,66:66+HEIGHT,x:x+w,:3]
            result.paste(Image.fromarray(region),(w*col,TOP))
            label='Reference' if name=='native' else 'Midpoint' if not t%2 else 'Source'
            if name in trace:
                label=states[trace[name][t][3]]
            if timing:
                lag = trace[name][t][4] if name in trace else str(offset)
                label += '    /    offset '+lag
            draw.text((col*w+20,H-44),label,font=small,fill=models[name][1])
            draw.text(((col+1)*w-18,H-44),f'{t:02d}',font=small,fill='#bcbacd',anchor='ra')
        if poster and t==poster[1]:
            result.save(dest/(poster[0]+'.png'))
        yield result

scenes=[
 ('market90','45 → 90     /     FENCE AND FABRIC',870,5,71,('detail',20)),
 ('market60','30 → 60     /     TURN AND STOP',303,5,47,('lcd',18)),
 ('market90-uneven','IRREGULAR INPUT     /     LATE ARRIVAL',684,5,47,('arrival',9)),
 ('market60-uneven','IRREGULAR INPUT     /     LATE ARRIVAL',280,5,47,('recovery',30)),
 ('market90-25','25 FPS INPUT     /     TURN AND REVERSAL',365,16,70,('reverse',48)),
 ('market90-20','20 FPS INPUT     /     EDGE DETAIL',720,16,69,('edge',23)),
 ('market90','45 → 90     /     FOREGROUND AND SIGHT',320,5,71,('sight',22))]
ff=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','15','-i','-','-an','-vcodec','libx264','-preset','veryfast','-threads','2','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(dest/'Eclipse-1.0.2-turns.mp4')]
n=0
with sp.Popen(ff,stdin=sp.PIPE) as movie:
    with movie.stdin as stdin:
        for scene in scenes:
            for image in clip(*scene):
                stdin.write(image.tobytes())
                n+=1
assert movie.returncode==0
print(n,'video frames')
