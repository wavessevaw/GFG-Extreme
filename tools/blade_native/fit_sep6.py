"""Fit Blade phase banks to the actual SEP6 shader and Focus, with separate held-out images."""
import argparse, json, re, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from skimage import data

LUMA=np.array([.2126,.7152,.0722],np.float32)
def lum(img): return img[...,:3].astype(np.float32)@LUMA/255
def lap(a): return 4*a[1:-1,1:-1]-a[:-2,1:-1]-a[2:,1:-1]-a[1:-1,:-2]-a[1:-1,2:]
def smooth(a,b,v):
    t=np.clip((v-a)/(b-a),0,1); return t*t*(3-2*t)
def features(src, focus):
    y=lum(src); h,w=y.shape
    p=np.pad(y,2,mode="edge")
    v=np.stack([p[j:j+h,i:i+w]-y for j in range(5) for i in range(5) if (j,i)!=(2,2)],axis=-1)
    span=np.maximum(0,v.max(-1))-np.minimum(0,v.min(-1))
    g=smooth(.008,.045,span) if focus else smooth(.045,.085,span)
    g*=1-smooth(.36,.65,span)
    yy,xx=np.indices((h,w))
    full=np.insert(v,12,0,axis=-1).reshape(h,w,5,5)
    full=np.where((xx%5>2)[...,None,None],full[:,:,:,::-1],full)
    full=np.where((yy%5>2)[...,None,None],full[:,:,::-1,:],full)
    v=np.delete(full.reshape(h,w,25),12,axis=-1)
    phase=3*np.minimum(yy%5,4-yy%5)+np.minimum(xx%5,4-xx%5)
    # Exact same nearest-neighbour term and gates as the GLSL implementation.
    near=-.25*(v[...,7]+v[...,11]+v[...,12]+v[...,16])
    return y,v,phase,g,near

def run(b,tool,opts,raw):
    return subprocess.run([str(b/tool),str(b),*opts],input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout
def read(raw): return np.frombuffer(raw,np.uint8).reshape(800,1280,4)
def pairs(names,seed,count):
    rng=np.random.default_rng(seed)
    images=[Image.fromarray(getattr(data,n)()).convert("RGB") for n in names]
    for k in range(count):
        ref=Image.new("RGBA",(1280,800));low=Image.new("RGBA",(1024,640))
        for i in range(16):
            img=images[(i+k*3)%len(images)]
            scale=float(rng.uniform(.85,1.8))
            w=max(320,round(img.width*scale));h=max(200,round(img.height*scale))
            im=img.resize((w,h),Image.Resampling.LANCZOS)
            x=int(rng.integers(0,w-320+1));y=int(rng.integers(0,h-200+1))
            crop=im.crop((x,y,x+320,y+200)).convert("RGBA")
            if rng.random()<.5: crop=crop.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            down=crop.resize((256,160),[Image.Resampling.BICUBIC,Image.Resampling.LANCZOS,Image.Resampling.BILINEAR][(i+k)%3])
            ref.paste(crop,((i%4)*320,(i//4)*200));low.paste(down,((i%4)*256,(i//4)*160))
        yield np.asarray(ref),low.tobytes()

def fit(b):
    gram=np.zeros((2,9,24,24));rhs=np.zeros((2,9,24))
    for k,(target,raw) in enumerate(pairs(["camera","coins","moon","page","text","astronaut","chelsea","coffee","rocket","horse"],413,4)):
        t=lum(target)
        for f in (0,1):
            src=read(run(b,"kfg_stacktest",["--no-blade"]+([] if f else ["--no-focus"]),raw))
            y,v,phase,g,near=features(src,bool(f))
            yy,xx=np.indices(y.shape);valid=(xx%320>=4)&(xx%320<316)&(yy%200>=4)&(yy%200<196)&(g>.1)
            target_delta=t-y-.16*g*near
            for j in range(9):
                mask=valid&(phase==j)
                a=(v[mask]*g[mask,None]).astype(np.float64);z=target_delta[mask].astype(np.float64)
                gram[f,j]+=a.T@a;rhs[f,j]+=a.T@z
        print("fitted mosaic",k,flush=True)
    return gram,rhs

def oldweights(shader):
    s=shader.read_text().split("void bladeStore")[0]
    rows=re.findall(r"case \d+: return (.*?);",s,re.S)
    w=np.array([[float(n) for v in re.findall(r"vec4\(([^)]+)\)",row) for n in v.split(",")] for row in rows])
    assert w.shape==(18,24)
    return w.reshape(2,9,24)
def predict(src,feat,w):
    y,v,phase,g,near=feat
    d=np.clip(g*(np.sum(v*w[phase],axis=-1)+.16*near),-.07,.07)
    rgb=src[...,:3].astype(np.float32)/255
    d=np.clip(d,-rgb.min(-1),1-rgb.max(-1))
    out=np.rint(np.clip(rgb+d[...,None],0,1)*255).astype(np.uint8)
    return lum(out)
def metrics(y,t,base):
    return [float(np.sqrt(np.mean((y-t)**2))),float(np.sqrt(np.mean((lap(y)-lap(t))**2))),float(np.mean(np.abs(y-base)))]
def emit(w):
    lines=["float bladeFit(int bank, vec4 v0, vec4 v1, vec4 v2, vec4 v3, vec4 v4, vec4 v5) {","    switch(bank) {"]
    for k,row in enumerate(w.reshape(18,24)):
        terms=["dot(v%d,vec4(%s))"%(j,",".join(f"{n:.8f}" for n in row[j*4:j*4+4])) for j in range(6)]
        lines.append("    case %d: return "%k+"\n        + ".join(terms)+";")
    return "\n".join(lines+["    }","    return 0.;","}"])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("bench",type=Path);p.add_argument("shader",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();b=a.bench.resolve();a.out.mkdir(parents=True,exist_ok=True)
    old=oldweights(a.shader);gram,rhs=fit(b)
    candidates={"old":old}
    for reg in (.6,3.,12.):
        w=np.linalg.solve(gram+reg*np.eye(24),rhs[...,None])[...,0]
        for blend in (.5,1.):
            candidates[f"ridge{reg}-blend{blend}"]=old*(1-blend)+w*blend
    # Validation images are separate from the training set and the four game/material test scenes.
    scores={name:[[],[]] for name in candidates}
    for target,raw in pairs(["brick","grass","gravel"],991,2):
        t=lum(target)
        for f in (0,1):
            src=read(run(b,"kfg_stacktest",["--no-blade"]+([] if f else ["--no-focus"]),raw)); feat=features(src,bool(f));base=feat[0]
            m0=metrics(base,t,base)
            for name,w in candidates.items():
                m=metrics(predict(src,feat,w[f]),t,base)
                scores[name][f].append([m[0]/m0[0],m[1]/m0[1],m[2]*255])
    summary={name:[np.mean(values,axis=0).tolist() for values in banks] for name,banks in scores.items()}
    chosen=[]
    for f in (0,1):
        # Prefer better native-reference fidelity, not simply higher sharpness.
        # Avoid selecting a barely active model.
        eligible=[n for n in candidates if summary[n][f][2]>=.25]
        name=min(eligible,key=lambda n:summary[n][f][0]+summary[n][f][1])
        chosen.append(name)
    weights=np.stack([candidates[name][f] for f,name in enumerate(chosen)])
    assert np.isfinite(weights).all() and np.max(np.abs(weights))<2
    table=emit(weights)
    (a.out/"bladeFit.glsl").write_text(table+"\n")
    (a.out/"metrics.json").write_text(json.dumps({"selected":chosen,"validation":summary},indent=2))
    print("FIT_RESULT",json.dumps({"selected":chosen,"validation":summary}),flush=True)
    print("BEGIN_BLADE_TABLE\n"+table+"\nEND_BLADE_TABLE",flush=True)
if __name__=="__main__":main()
