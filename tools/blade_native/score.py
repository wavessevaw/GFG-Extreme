"""Measure terminal phase-conditioned filters on cached matched native/readback frames."""
from fit import features,LUMA
from pathlib import Path
from PIL import Image
import numpy as np
import sys,json
import itertools
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location("materials",Path(__file__).parents[1]/"blade/materials.py")
materials=module_from_spec(spec);spec.loader.exec_module(materials)
def apply(rgb,weights,k):
    y,v,phase,g=features(rgb)
    delta=np.zeros_like(y)
    for i in range(9):
        m=phase==i
        delta[m]=v[m]@weights[i]
    # Optional cross-shaped high-band calibration within the supported texture area.
    band=-.25*(v[:,:,7]+v[:,:,17]+v[:,:,11]+v[:,:,13])
    delta=g*(delta+k*band)
    delta=np.clip(delta,-.07,.07)
    return np.rint(255*np.clip(rgb+np.clip(delta,-rgb.min(-1),1-rgb.max(-1))[:,:,None],0,1))/255
def hp(a): return 4*a[1:-1,1:-1]-a[2:,1:-1]-a[:-2,1:-1]-a[1:-1,2:]-a[1:-1,:-2]
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("weights","cached","photos","captures"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    weights=np.load(args.weights)[1].astype(np.float32)
    for scene in ('lab','game','holdout','materials'):
        result={}
        for i in range(3):
            rgb=np.fromfile(args.cached/f'b2-{scene}'/f'{i}.focus',np.uint8).reshape(800,1280,4)[:,:,:3]/np.float32(255)
            if scene=='lab':
                canvas=Image.new("RGB",(1290,800))
                for j,name in enumerate(('brick','grass','gravel')):
                    im=Image.open(args.photos/(name+'.png')).convert('RGB').resize((430,400),Image.Resampling.LANCZOS)
                    for y in (0,400):canvas.paste(im,(430*j,y))
                truth=canvas.crop((i,0,i+1280,800))
            elif scene=='materials':truth=materials.frame(1280,i)
            else:truth=Image.open(args.captures/('demo1' if scene=='game' else 'demo')/f'1280x800/{i}.png').convert('RGB')
            t=np.asarray(truth,dtype=np.float32)@LUMA/255
            for k in (0,.2,.4,.6):
                a=apply(rgb,weights,k)@LUMA
                result.setdefault(k,[]).append([np.sqrt(np.mean(hp(a-t)**2))*255,np.sqrt(np.mean(hp(a)**2)/np.mean(hp(t)**2))])
        print(scene,{k:np.round(np.mean(v,axis=0),3).tolist() for k,v in result.items()},flush=True)
