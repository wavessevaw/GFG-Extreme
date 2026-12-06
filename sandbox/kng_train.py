"""Train three small neural dynamics models on counterfactual branches.
NumPy is offline-only. Training, validation, held-out testing use disjoint seeds.
No model weights are installed in production.
"""
import argparse,json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"py_modules"))
from gfg_plugin.neural_governor import FEATURES,HORIZONS,SHAPES,features,action_features,Ensemble
from sandbox.kng_plant import State,scenario,step

def dataset(start,n,split):
    X=[]; A=[]; Y=[]; group=[]
    for seed in range(start,start+n):
        g,loads,cause,onset,duration=scenario(seed,80,split)
        rng=np.random.default_rng(seed)
        initial=float(rng.integers(6,15))
        s=State(initial,initial,50.,10,int(rng.integers(0,200)))
        hist=[]
        for t in range(65):
            # Randomized power interventions, not a legacy-controller imitation.
            target=s.limit
            if t%5==0:
                target=float(np.clip(target+rng.choice([-2,-1,0,1,2]),4,15))
            s,obs,_=step(g,s,loads[t],target)
            hist.append(features(**obs))
            if t<11 or t%4!=3:
                continue
            for delta in (-1,0,1,2):
                new=float(np.clip(s.limit+delta,4,15))
                branch=s; outcomes=[]
                for l in loads[t+1:t+16]:
                    branch,_,raw=step(g,branch,l,new)
                    outcomes.append(raw)
                if len(outcomes)!=15:
                    continue
                q=np.array(outcomes)
                y=[]
                for h in HORIZONS:
                    y.extend([*q[:h].mean(axis=0),q[:h,0].min()])
                X.append(np.array(hist[-12:]).reshape(-1))
                A.append(action_features(s.limit,new,g.cap,s.age))
                Y.append(y);group.append((seed,t,cause,delta))
    return np.array(X,dtype=np.float32),np.array(A,dtype=np.float32),np.array(Y,dtype=np.float32),group

def init(rng):
    return [[(rng.standard_normal((n,m))*math.sqrt(2/n)).astype(np.float32),np.zeros(m,np.float32)] for n,m in SHAPES]

def forward(p,x,a):
    h0=x@p[0][0]+p[0][1]; r0=np.maximum(h0,0)
    h1=r0@p[1][0]+p[1][1]; r1=np.maximum(h1,0)
    z=np.concatenate((r1,a),axis=1)
    h2=z@p[2][0]+p[2][1];r2=np.maximum(h2,0)
    y=r2@p[3][0]+p[3][1]
    return y,(x,h0,r0,h1,z,h2,r2)

def train(x,a,y,val,seed,epochs):
    rng=np.random.default_rng(seed);p=init(rng)
    m=[[np.zeros_like(v) for v in l] for l in p]
    v=[[np.zeros_like(z) for z in l] for l in p]
    best=None; best_loss=1e9; it=0
    weights=np.tile(np.array([2.,2.,.7,2.5],np.float32),3)
    for epoch in range(epochs):
        for ids in np.array_split(rng.permutation(len(x)),max(1,len(x)//256)):
            pred,(xx,h0,r0,h1,z,h2,r2)=forward(p,x[ids],a[ids])
            d=(pred-y[ids])*weights*(2/pred.size)
            grads=[None]*4
            grads[3]=[r2.T@d,d.sum(axis=0)]
            d=(d@p[3][0].T)*(h2>0)
            grads[2]=[z.T@d,d.sum(axis=0)]
            d=(d@p[2][0].T)[:,:12]*(h1>0)
            grads[1]=[r0.T@d,d.sum(axis=0)]
            d=(d@p[1][0].T)*(h0>0)
            grads[0]=[xx.T@d,d.sum(axis=0)]
            it+=1
            for j in range(4):
                for k in range(2):
                    grad=np.clip(grads[j][k],-1,1)
                    m[j][k]=.9*m[j][k]+.1*grad
                    v[j][k]=.999*v[j][k]+.001*grad**2
                    p[j][k]-=.001*(m[j][k]/(1-.9**it))/(np.sqrt(v[j][k]/(1-.999**it))+1e-8)
        vx,va,vy,_=val
        loss=float(np.mean((forward(p,vx,va)[0]-vy)**2*weights))
        if loss<best_loss:
            best_loss=loss;best=[[z.copy() for z in l] for l in p]
    return best,best_loss

def metrics(pred,y):
    err=np.abs(pred-y).reshape(-1,3,4)
    return dict(mae=err.mean(axis=0).tolist(),p95=np.quantile(err,.95,axis=0).tolist())

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--train-games",type=int,default=300)
    p.add_argument("--epochs",type=int,default=45)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    trainset=dataset(1000,a.train_games,"train")
    val=dataset(200000,60,"train")
    test=dataset(300000,100,"test")
    x,act,y,_=trainset
    models=[];losses=[]
    for seed in (17,71,123):
        model,loss=train(x,act,y,val,seed,a.epochs)
        models.append(model);losses.append(loss)
        print("MODEL",seed,"validation loss",loss,flush=True)
    payload=dict(schema=1,features=list(FEATURES),horizons=list(HORIZONS),
        models=[[dict(w=w.T.tolist(),b=b.tolist()) for w,b in m] for m in models])
    path=a.out/"weights.json";path.write_text(json.dumps(payload,separators=(",",":")))
    tx,ta,ty,tg=test
    preds=np.array([forward(m,tx,ta)[0] for m in models])
    mean=preds.mean(axis=0)
    # Persistence is a deliberately action-independent comparator.
    now=tx[:,-16:]
    persistence=np.tile(np.stack([now[:,0],now[:,1],now[:,3],now[:,0]],axis=1),(1,3))
    ens=Ensemble.load(path)
    for i in range(0,len(tx),max(1,len(tx)//50)):
        got=ens.predict(tx[i].reshape(12,16).tolist(),[ta[i].tolist()])[0]["mean"]
        assert np.max(np.abs(np.array(got)-mean[i]))<2e-5
    # The same history has four branches. Compare predicted and actual gain
    # of +2 W versus hold, not just absolute forecast error.
    assert len(tx)%4==0
    gain=mean[3::4,4]-mean[1::4,4]
    true=ty[3::4,4]-ty[1::4,4]
    strong=true>.05; flat=np.abs(true)<.015
    report=dict(train_rows=len(x),validation_rows=len(val[0]),test_rows=len(tx),
        parameters_per_model=sum(z.size for l in models[0] for z in l),validation_loss=losses,
        network=metrics(mean,ty),persistence=metrics(persistence,ty),
        gain_mae=float(np.mean(np.abs(gain-true))),
        strong_gain_cases=int(strong.sum()),strong_gain_detected=float(np.mean(gain[strong]>.025)) if strong.any() else None,
        flat_cases=int(flat.sum()),flat_false_gain=float(np.mean(gain[flat]>.05)) if flat.any() else None,
        inference_parity="pass",scope="synthetic held-out distribution, no hardware or controller claim")
    (a.out/"report.json").write_text(json.dumps(report,indent=2))
    print("KNG_REPORT",json.dumps(report),flush=True)

if __name__=="__main__":
    main()
