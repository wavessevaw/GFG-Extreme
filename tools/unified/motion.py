"""Run FG before the full spatial stack and make an 800p midpoint comparison."""
from pathlib import Path
import json
import subprocess as sp
import sys
import numpy as np
from PIL import Image
b,inputs,pair,out=map(Path,sys.argv[1:])
report={}
for scene in ('game','holdout'):
    folder=inputs/scene
    raw=[Image.open(folder/'640p'/f'{i}.png').convert('RGBA').tobytes() for i in range(5)]
    native=np.stack([np.asarray(Image.open(folder/'800p'/f'{i}.png').convert('RGB'),np.float32) for i in (1,3)])
    gen=sp.run([pair,b,'rgba'],input=raw[0]+raw[2]+raw[2]+raw[4],check=True,capture_output=True)
    stats={'fg':gen.stderr.decode().splitlines()}
    for label,flags in [('audit2',['--audit-reference']),('sep6',[])]:
        replay=sp.run([b/'kfg_stacktest',b,*flags],input=gen.stdout,check=True,capture_output=True)
        rgb=np.frombuffer(replay.stdout,np.uint8).reshape((2,800,1280,4))[:,:,:,:3]
        stats[label]={'midpoint_psnr_db':float(10*np.log10(255**2/np.mean((rgb-native)**2)))}
    report[scene]=stats
# Two grey levels leave headroom for both light and dark edge overshoot.
# The crossing is vertical for the top half and diagonal in the bottom half.
y,x=np.indices((640,1024))
raw=np.broadcast_to(np.where(x >= np.where(y<320,511,391+(y-320)//2),192,64).astype(np.uint8)[:,:,None],(640,1024,4)).copy()
raw[:,:,3]=255
for label,flags in [('audit2',['--audit-reference']),('sep6',[])]:
    for mode,post in [('sr',['--no-focus','--no-blade']),('full',[])]:
        r=sp.run([b/'kfg_stacktest',b,*flags,*post],input=raw.tobytes(),capture_output=True,check=True)
        a=np.frombuffer(r.stdout,np.uint8).reshape(800,1280,4)[:,:,0]
        report.setdefault('edge',{})[label+'-'+mode]={'min':int(a.min()),'max':int(a.max()),'out_of_range_pct':float(np.mean((a<64)|(a>192))*100)}
(out/'motion.json').write_text(json.dumps(report,indent=2)+'\n')
edge = report['edge']
assert edge['sep6-sr']['min'] >= 63 and edge['sep6-sr']['max'] <= 193
assert 64-edge['sep6-full']['min'] <= 64-edge['audit2-full']['min']
assert edge['sep6-full']['max']-192 <= edge['audit2-full']['max']-192
