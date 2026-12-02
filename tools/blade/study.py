"""Reproduce the Gamescope FX equation on 8-bit SDR readbacks from Kedavra."""
from pathlib import Path
import argparse, json, os, subprocess
import numpy as np
from PIL import Image, ImageDraw
parser=argparse.ArgumentParser()
for key in ("replay","bench","train","out","temp"): parser.add_argument(key,type=Path)
parser.add_argument("--game",type=Path)
parser.add_argument("--materials",action="store_true")
parser.add_argument("--render",type=Path)
parser.add_argument("--spv",type=Path)
parser.add_argument("--pre-spv",type=Path)
args=parser.parse_args()
replay,bench,train,out,temp=args.replay,args.bench,args.train,args.out,args.temp
out.mkdir(exist_ok=True,parents=True)
temp.mkdir(exist_ok=True,parents=True)
env=dict(os.environ,VK_ICD_FILENAMES=os.environ['VK_ICD_FILENAMES'])
def smooth(a,b,x):
    t=np.clip((x-a)/(b-a),0,1)
    return t*t*(3-2*t)
def luma(x):
    return x@np.array([.2126,.7152,.0722],dtype=np.float32)
def blade(rgb,gain):
    y=luma(rgb); p=np.pad(y,2,mode='edge'); h,w=y.shape
    def tap(x,k): return p[2+k:2+k+h,2+x:2+x+w]
    l,r,t,b=[tap(*xy) for xy in [(-1,0),(1,0),(0,-1),(0,1)]]
    near=y-(l+r+t+b)*.25
    wide=y-(tap(-2,0)+tap(2,0)+tap(0,-2)+tap(0,2))*.25
    span=np.max([l,r,t,b,y],axis=0)-np.min([l,r,t,b,y],axis=0)
    edge=(abs(r-l)+abs(b-t))/(abs(l-y)+abs(r-y)+abs(t-y)+abs(b-y)+.008)
    gate=(1-.70*smooth(.48,.98,edge))*smooth(.012,.065,span)*(1-smooth(.28,.65,span))
    nw,ne,sw,se=[tap(*xy) for xy in [(-1,-1),(1,-1),(-1,1),(1,1)]]
    guard=np.stack([y,nw,ne,sw,se,tap(-2,0),tap(2,0),tap(0,-2),tap(0,2)])
    gate*=1-smooth(.32,.60,np.ptp(guard,axis=0))
    def support(c,a,b):
        return np.sign(c)*np.maximum(0,np.minimum(abs(c),np.minimum(np.sign(c)*a,np.sign(c)*b)))
    rx=support(y-.5*(l+r),t-.5*(nw+ne),b-.5*(sw+se))
    ry=support(y-.5*(t+b),l-.5*(nw+sw),r-.5*(ne+se))
    ridge=(rx*abs(rx)+ry*abs(ry))/(abs(rx)+abs(ry)+.002)
    delta=np.clip(gate*((gain+.36*(1-smooth(.045,.15,span)))*wide-.70*near+.55*ridge),-.18*span,.18*span)
    return np.rint(255*(rgb+np.clip(delta,-rgb.min(2),1-rgb.max(2))[:,:,None]))/255
def hp(y): return 4*y[1:-1,1:-1]-y[1:-1,:-2]-y[1:-1,2:]-y[:-2,1:-1]-y[2:,1:-1]
def rgbim(x):return Image.fromarray(np.uint8(np.rint(np.clip(x,0,1)*255)))
canvas=Image.new("RGB",(1290,800))
for i,name in enumerate(["brick","grass","gravel"]):
    tex=Image.open(train/(name+".png")).convert("RGB")
    for x in range(i*430,(i+1)*430,430):
        for y in range(0,800,400): canvas.paste(tex.resize((430,400),Image.Resampling.LANCZOS),(x,y))
truth=[canvas.crop((f,0,f+1280,800)) for f in range(5)]
low=[im.resize((1024,640),Image.Resampling.LANCZOS) for im in truth]
if args.materials:
    from materials import frame
    truth=[frame(1280,t) for t in range(5)]
    low=[frame(1024,t) for t in range(5)]
if args.game:
    def frames(size):
        return [Image.open(args.game/size/f"{i}.png").convert("RGB") for i in range(5)]
    truth,low=frames("1280x800"),frames("1024x640")
raw=subprocess.check_output([replay,bench],input=b"".join(im.convert("RGBA").tobytes() for im in low),env=env)
size=1280*800*4
manifest=temp/'batch'
for i in range(5): (temp/f'{i}.rgba').write_bytes(raw[i*size:(i+1)*size])
manifest.write_text(''.join(f'1280 800 detail=1 {temp}/{i}.rgba {temp}/{i}.focus 1\n' for i in range(5)))
subprocess.run([bench/'kfg_posttest','--spv',bench,'--batch',manifest],env=env,check=True,stdout=subprocess.DEVNULL)
if args.pre_spv:
    source=b"".join(subprocess.check_output([args.render,bench,args.pre_spv,"1024","640"],
                  input=im.convert("RGBA").tobytes(),env=env) for im in low)
    pre=subprocess.check_output([replay,bench],input=source,env=env)
    for i in range(5): (temp/f"{i}.pre").write_bytes(pre[i*size:(i+1)*size])
    manifest.write_text("".join(f"1280 800 detail=1 {temp}/{i}.pre {temp}/{i}.final 1\n" for i in range(5)))
    subprocess.run([bench/"kfg_posttest","--spv",bench,"--batch",manifest],env=env,check=True,stdout=subprocess.DEVNULL)
rows={};prev={}
for i,im in enumerate(truth):
    def read(ext):return np.frombuffer((temp/f'{i}.{ext}').read_bytes(),np.uint8).reshape(800,1280,4)[:,:,:3].astype(np.float32)/255
    ref=np.asarray(im,dtype=np.float32)/255
    sr=read('rgba');focus=read('focus')
    variants={'Native':ref,'SR':sr,'Focus':focus,'Blade':blade(focus,-.20),'Lower target':blade(focus,-.32)}
    if args.render:
        raw=subprocess.check_output([args.render,bench,args.spv],input=(temp/f"{i}.focus").read_bytes(),env=env)
        actual=np.frombuffer(raw,np.uint8).reshape(800,1280,4)[:,:,:3]/255
        assert np.max(abs(actual-variants["Blade"])) < 1.01/255
        variants["Blade"]=actual
    if args.pre_spv:
        variants["Post-placement trial"]=variants["Blade"]
        variants["Blade"]=read("final")
    if i==0: panel=Image.new('RGB',(960,4*176))
    for j,(label,x) in enumerate(variants.items()):
        y=luma(x); e=y-luma(ref)
        rows.setdefault(label,[]).append([np.sqrt(np.mean(hp(y)**2)/np.mean(hp(luma(ref))**2)),255*np.sqrt(np.mean(hp(e)**2)),255*np.mean(abs(e-prev[label])) if i else np.nan])
        prev[label]=e
        if not i and j<4:
            for k,xc in enumerate([125,604,1010]): panel.paste(rgbim(x).crop((xc,100,xc+160,180)).resize((320,160),Image.Resampling.NEAREST),(320*k,176*j+16))
            ImageDraw.Draw(panel).text((4,176*j),{"Focus":"SR + Focus","Blade":"Blade + SR + Focus","Native":"Native 800p"}.get(label,label))
    if not i:
        panel.save(out/'comparison.png')
        for label,x in variants.items(): rgbim(x).save(out/(label+'.png'))
(out/'metrics.json').write_text(json.dumps({k:np.nanmean(v,axis=0).tolist() for k,v in rows.items()},indent=2))
