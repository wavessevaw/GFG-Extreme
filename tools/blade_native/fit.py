"""Fit a phase-conditioned correction to the output of the real SR and Focus modules."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
import subprocess

LUMA=np.float32([.2126,.7152,.0722])
OFFSETS=[(x,y) for y in range(-2,3) for x in range(-2,3) if (x,y)!=(0,0)]
def features(img):
    y=img@LUMA
    h,w=y.shape
    padded=np.pad(y,2,mode='edge')
    taps=np.stack([padded[2+j:2+j+h,2+i:2+i+w]-y for i,j in OFFSETS],-1)
    span=taps.max(-1)-taps.min(-1)
    def smooth(a,b,v):
        t=np.clip((v-a)/(b-a),0,1)
        return t*t*(3-2*t)
    gate=smooth(.008,.045,span)*(1-smooth(.36,.65,span))
    yy,xx=np.indices((h,w))
    # Reflect around the central output sample in a five-phase cell.
    full=np.concatenate((taps[:,:,:12],np.zeros((h,w,1),np.float32),taps[:,:,12:]),-1).reshape(h,w,5,5)
    full=np.where((xx%5>2)[:,:,None,None],full[:,:,:,::-1],full)
    full=np.where((yy%5>2)[:,:,None,None],full[:,:,::-1,:],full)
    v=full.reshape(h,w,25)
    phase=3*np.minimum(yy%5,4-yy%5)+np.minimum(xx%5,4-xx%5)
    return y,v,phase,gate
def fit(args):
    args.tmp.mkdir(parents=True, exist_ok=True)
    rng=np.random.default_rng(413)
    pairs=[]
    for d in (args.train,args.other):
        for p in sorted(d.iterdir()):
            if p.suffix.lower() not in ('.jpg','.png') or p.stem in ('brick','grass','gravel'):continue
            im=Image.open(p).convert("RGB")
            for k in range(6):
                size=int(rng.integers(250,500));crop=im.resize((size,size),Image.Resampling.LANCZOS)
                x=int(rng.integers(size-240));y=int(rng.integers(size-160))
                ref=crop.crop((x,y,x+240,y+160))
                low=ref.resize((192,128),[Image.Resampling.BICUBIC,Image.Resampling.LANCZOS,Image.Resampling.BILINEAR][k%3])
                pairs.append((ref,low))
    raw=subprocess.check_output([args.replay,args.bench],input=b''.join(l.convert('RGBA').tobytes() for r,l in pairs))
    size=240*160*4
    rows=[]
    for i in range(len(pairs)):
        src=args.tmp/f'{i}.sr';src.write_bytes(raw[i*size:(i+1)*size])
        rows.append(f"240 160 detail=1 {src} {args.tmp}/{i}.focus 1")
    batch=args.tmp/'manifest';batch.write_text('\n'.join(rows)+'\n')
    subprocess.run([args.bench/'kfg_posttest','--spv',args.bench,'--batch',batch],check=True,stdout=subprocess.DEVNULL)
    # Train two coefficient banks, one for reconstructed frames without Focus,
    # one for frames with Focus. Both use identical texture and contour handling.
    result=[]
    for ext in ('sr','focus'):
        gram=np.zeros((9,25,25));rhs=np.zeros((9,25))
        for i,(ref,_) in enumerate(pairs):
            source=np.fromfile(args.tmp/f'{i}.{ext}',np.uint8).reshape(160,240,4)[:,:,:3]/np.float32(255)
            y,v,phase,g=features(source)
            target=np.asarray(ref,dtype=np.float32)@LUMA/255-y
            # Border pixels may have extension/padding effects.
            valid=np.zeros_like(g,dtype=bool);valid[4:-4,4:-4]=True
            for k in range(9):
                mask=valid&(phase==k)&(g>.1)
                a=v[mask]*g[mask,None]
                gram[k]+=a.T@a;rhs[k]+=a.T@target[mask]
        result.append(np.linalg.solve(gram+.6*np.eye(25),rhs[:,:,None])[:,:,0])
    np.save(args.output,result)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('replay','bench','train','other','tmp','output'):p.add_argument(name,type=Path)
    fit(p.parse_args())
