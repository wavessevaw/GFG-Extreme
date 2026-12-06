"""Direct supervised treatment effects, separate hold head, paired groups.
Only synthetic data; validation is disjoint and no test-based checkpoint selection.
"""
import argparse,json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"py_modules"))
from gfg_plugin.neural_governor import FEATURES,HORIZONS
from gfg_plugin.kng_factorized import SHAPES,FactorizedEnsemble
from sandbox.kng_train import dataset,metrics

def group(data):
    x,a,y,g=data
    assert len(x)%4==0
    xx=x.reshape(-1,4,192)
    assert np.array_equal(xx[:,0],xx[:,1]) and np.array_equal(xx[:,1],xx[:,3])
    return xx[:,0].copy(),a.reshape(-1,4,4),y.reshape(-1,4,12),g[::4]

def init(rng):
    return [[(rng.standard_normal((n,m))*math.sqrt(2/n)).astype(np.float32),
              np.zeros(m,np.float32)] for n,m in SHAPES]

def forward(p,x,a):
    h0=x@p[0][0]+p[0][1];r0=np.maximum(h0,0)
    h1=r0@p[1][0]+p[1][1];r1=np.maximum(h1,0)
    hold=r1@p[2][0]+p[2][1]
    z=np.concatenate((np.repeat(r1[:,None,:],4,axis=1),a),axis=2)
    h2=z@p[3][0]+p[3][1];r2=np.maximum(h2,0)
    scale=3*a[:,:,1:2]
    effect=(r2@p[4][0]+p[4][1])*scale
    return hold,effect,(x,h0,r0,h1,r1,z,h2,r2,scale)

HOLD_W=np.tile(np.array([2.,2.,.8,2.],np.float32),3)
EFFECT_W=np.tile(np.array([5.,5.,1.,3.],np.float32),3)

def loss_grad(p,x,a,y):
    hold,effect,(x,h0,r0,h1,r1,z,h2,r2,scale)=forward(p,x,a)
    truehold=y[:,1]
    trueeffect=y-y[:,1:2,:]
    er=effect-trueeffect
    # Positive false gains are penalized especially on genuinely flat upward
    # branches. Negative effects and real gains remain in the objective.
    flat=(np.abs(trueeffect)<.018)&(scale>0)
    performance=np.tile(np.array([1.,1.,0.,1.],np.float32),3)
    penalty=1.+2.*flat*(er>0)*performance
    dh=(hold-truehold)*HOLD_W*(2/hold.size)
    de=er*EFFECT_W*penalty*(2/effect.size)
    grad=[None]*5
    grad[2]=[r1.T@dh,dh.sum(axis=0)]
    dc=(de*scale).reshape(-1,12)
    rr=r2.reshape(-1,16);zz=z.reshape(-1,20)
    grad[4]=[rr.T@dc,dc.sum(axis=0)]
    dz=(dc@p[4][0].T)*(h2.reshape(-1,16)>0)
    grad[3]=[zz.T@dz,dz.sum(axis=0)]
    d1=(dh@p[2][0].T+(dz@p[3][0].T).reshape(-1,4,20)[:,:,:16].sum(axis=1))*(h1>0)
    grad[1]=[r0.T@d1,d1.sum(axis=0)]
    d0=(d1@p[1][0].T)*(h0>0)
    grad[0]=[x.T@d0,d0.sum(axis=0)]
    loss=float(np.mean((hold-truehold)**2*HOLD_W)+np.mean(er**2*EFFECT_W*penalty))
    return loss,grad

def fit(data,val,seed,epochs):
    x,a,y,_=data
    rng=np.random.default_rng(seed);p=init(rng)
    m=[[np.zeros_like(v) for v in l] for l in p]
    v=[[np.zeros_like(z) for z in l] for l in p]
    best=None;best_loss=1e9;it=0
    for epoch in range(epochs):
        for ids in np.array_split(rng.permutation(len(x)),max(1,len(x)//128)):
            _,grad=loss_grad(p,x[ids],a[ids],y[ids])
            it+=1
            for j in range(5):
                for k in range(2):
                    g=np.clip(grad[j][k],-1,1)
                    m[j][k]=.9*m[j][k]+.1*g
                    v[j][k]=.999*v[j][k]+.001*g*g
                    p[j][k]-=.001*(m[j][k]/(1-.9**it))/(np.sqrt(v[j][k]/(1-.999**it))+1e-8)
        vh,ve,_=forward(p,val[0],val[1])
        true=val[2]-val[2][:,1:2,:]
        residual=ve-true
        loss=float(np.mean((vh-val[2][:,1])**2*HOLD_W)+np.mean(residual**2*EFFECT_W))
        if loss<best_loss:
            best_loss=loss;best=[[z.copy() for z in l] for l in p]
    return best,best_loss

def prediction(models,data):
    x,a,y,g=data
    preds=[]
    for p in models:
        hold,effect,_=forward(p,x,a)
        preds.append(hold[:,None,:]+effect)
    return np.array(preds)

def evaluate(pred,y,groups):
    gain=pred[:,3,4]-pred[:,1,4];true=y[:,3,4]-y[:,1,4]
    def subset(ids):
        g=gain[ids];t=true[ids]
        strong=t>.05;flat=np.abs(t)<.015
        return dict(n=len(g),gain_mae=float(np.mean(np.abs(g-t))),
                    strong_n=int(strong.sum()),strong_detected=float(np.mean(g[strong]>.025)) if strong.any() else None,
                    flat_n=int(flat.sum()),flat_false_gain=float(np.mean(g[flat]>.05)) if flat.any() else None)
    all_ids=np.ones(len(gain),bool)
    report=subset(all_ids)
    report["families"]={c:subset(np.array([g[2]==c for g in groups])) for c in sorted({g[2] for g in groups})}
    report["absolute"]=metrics(pred.reshape(-1,12),y.reshape(-1,12))
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--games",type=int,default=1500)
    p.add_argument("--epochs",type=int,default=70)
    args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    tr=group(dataset(1000,args.games,"train"))
    val=group(dataset(200000,100,"train"))
    test=group(dataset(300000,200,"test"))
    models=[]
    for seed in (17,71,123):
        model,loss=fit(tr,val,seed,args.epochs)
        models.append(model)
        print("FACTOR_MODEL",seed,"validation",loss,flush=True)
    weights=dict(schema=2,features=list(FEATURES),horizons=list(HORIZONS),
        models=[[dict(w=w.T.tolist(),b=b.tolist()) for w,b in m] for m in models])
    path=args.out/"factorized.json";path.write_text(json.dumps(weights,separators=(",",":")))
    vp=prediction(models,val).mean(axis=0)
    vo=val[2]
    margin=np.quantile((vo[:,2:4]-vo[:,1:2])-(vp[:,2:4]-vp[:,1:2]),.95,axis=0).clip(0)
    (args.out/"factorized-calibration.json").write_text(json.dumps(dict(schema=2,upper_gain_residual=margin.tolist())))
    preds=prediction(models,test)
    mean=preds.mean(axis=0)
    ens=FactorizedEnsemble.load(path)
    for i in range(0,len(mean),max(1,len(mean)//80)):
        got=ens.predict(test[0][i].reshape(12,16).tolist(),test[1][i].tolist())
        assert np.max(np.abs(np.array([p["mean"] for p in got])-mean[i]))<3e-5
        a=test[1][i,1].tolist()
        assert a[1]==0
        assert got[1]["mean"]==ens.predict(test[0][i].reshape(12,16).tolist(),[a])[0]["mean"]
    report=evaluate(mean,test[2],test[3])
    report.update(parameters=sum(w.size for l in models[0] for w in l),
                  train_groups=len(tr[0]),validation_groups=len(val[0]),test_groups=len(test[0]),
                  parity="pass",scope="synthetic validation, not hardware")
    (args.out/"factorized-report.json").write_text(json.dumps(report,indent=2))
    print("FACTOR_REPORT",json.dumps(report),flush=True)

if __name__=="__main__":
    main()
