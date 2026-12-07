"""Train incremental action-risk model on randomized and heuristic closed-loop
histories. Matched future load/noise for each action. No Phase 11 holdout in
training or validation. NumPy only in offline trainer.
"""
import argparse,json,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"py_modules"))
from gfg_plugin.neural_governor import FEATURES,features,action_features
from gfg_plugin.kng_risk import SHAPES,TARGETS,RiskEnsemble
from sandbox.kng_plant import State,scenario,stress_scenario,step
from sandbox.kng_volatility_challenges import volatile
from sandbox.kng_reserve_challenges import reserve_stress
from sandbox.kng_trust_challenges import trust_stress

DELTAS=(-2,-1,1,2)
def longest(b):
    cur=best=0
    for v in b:
        cur=cur+1 if v else 0;best=max(best,cur)
    return best

def dataset(start,n,split):
    X=[];A=[];Y=[];groups=[]
    for seed in range(start,start+n):
        if seed%5==0:g,loads,_,_=stress_scenario(seed,100,split)
        elif seed%5==1:g,loads,*_=scenario(seed,100,split)
        elif seed%5==2:g,loads,*_=volatile(seed)
        elif seed%5==3:g,loads,*_=reserve_stress(seed)
        else:g,loads,*_=trust_stress(seed)
        rng=np.random.default_rng(seed)
        initial=float(rng.integers(6,16))
        s=State(initial,initial,50.,10,int(rng.integers(0,200)))
        hist=[];last=None
        # Mix on-policy-like histories with randomized interventions.
        # Longer families are sampled at a random contiguous start; warmup
        # remains real simulated observation, never future labels.
        offset=int(rng.integers(0,max(1,len(loads)-100)))
        loads=loads[offset:offset+100]
        for t in range(85):
            target=s.limit
            if t%5==0:
                if seed%2 and last is not None:
                    ratio,pace,draw=last
                    delta=2 if ratio<.88 and draw*15>=target-1.2 else -1 if ratio>=.985 and pace>=.985 else 0
                    if rng.random()<.30:delta=int(rng.choice([-2,-1,0,1,2]))
                else:delta=int(rng.choice([-2,-1,0,1,2]))
                target=float(np.clip(target+delta,4,15))
            s,obs,last=step(g,s,loads[t],target)
            hist.append(features(**obs))
            if t<11 or t%4!=3:continue
            def branch(w):
                state=s;raw=[]
                for l in loads[t+1:t+16]:
                    state,_,q=step(g,state,l,w);raw.append(q)
                return np.array(raw)
            hold=branch(s.limit)
            hb=(hold[:,0]<.95)|(hold[:,1]<.93)
            for d in DELTAS:
                new=float(np.clip(s.limit+d,4,15))
                if abs(new-s.limit)<.05:continue
                q=branch(new);bad=(q[:,0]<.95)|(q[:,1]<.93)
                extra=[(bad[:h].sum()-hb[:h].sum())/h for h in (3,8,15)]
                # Event includes a meaningful incremental deficit, even
                # where a later recovery would hide it in the average.
                event=float((bad[:8]&~hb[:8]).sum()>=2)
                y=extra+[(longest(bad[:8])-longest(hb[:8]))/8,
                          float((hold[:8,2]-q[:8,2]).mean()),event]
                X.append(np.array(hist[-12:]).reshape(-1));A.append(action_features(s.limit,new,g.cap,s.age))
                Y.append(y);groups.append(seed)
    return (np.asarray(X,np.float32),np.asarray(A,np.float32),np.asarray(Y,np.float32),np.asarray(groups))

def init(r):
    return [[(r.standard_normal((n,m))*math.sqrt(2/n)).astype(np.float32),np.zeros(m,np.float32)] for n,m in SHAPES]
def forward(p,x,a):
    h=x@p[0][0]+p[0][1];r=np.maximum(h,0)
    k=r@p[1][0]+p[1][1];s=np.maximum(k,0)
    z=np.concatenate((s,a),axis=1)
    u=z@p[2][0]+p[2][1];v=np.maximum(u,0)
    y=v@p[3][0]+p[3][1]
    y[:,5]=1/(1+np.exp(-np.clip(y[:,5],-30,30)))
    return y,(x,h,r,k,z,u,v)
W=np.array([3.,5.,3.,3.,2.,1.],np.float32)
def loss_grad(p,x,a,y):
    pred,(x,h,r,k,z,u,v)=forward(p,x,a)
    err=pred-y
    # Extra deficits underestimated after descent are more costly.
    asym=np.ones_like(err)
    asym[:,:4]+=1.5*((a[:,1:2]<0)&(err[:,:4]<0)&(y[:,:4]>0))
    d=2*err*W*asym/len(x)
    d[:,5]=err[:,5]/len(x) # BCE gradient through sigmoid
    grad=[None]*4
    grad[3]=[v.T@d,d.sum(axis=0)]
    d=(d@p[3][0].T)*(u>0);grad[2]=[z.T@d,d.sum(axis=0)]
    d=(d@p[2][0].T)[:,:16]*(k>0);grad[1]=[r.T@d,d.sum(axis=0)]
    d=(d@p[1][0].T)*(h>0);grad[0]=[x.T@d,d.sum(axis=0)]
    return grad
def fit(data,val,seed,epochs):
    x,a,y,g=data;r=np.random.default_rng(seed);p=init(r)
    # Bootstrap by game, not by adjacent correlated history.
    games=np.unique(g);chosen=r.choice(games,len(games),replace=True)
    by_game={k:np.flatnonzero(g==k) for k in games}
    pool=np.concatenate([by_game[k] for k in chosen])
    m=[[np.zeros_like(v) for v in l] for l in p];v=[[np.zeros_like(z) for z in l] for l in p]
    best=None;bestloss=1e9;it=0
    for epoch in range(epochs):
        for ids in np.array_split(r.permutation(pool),max(1,len(pool)//256)):
            grads=loss_grad(p,x[ids],a[ids],y[ids]);it+=1
            for j in range(4):
                for k in range(2):
                    grad=np.clip(grads[j][k],-1,1)
                    m[j][k]=.9*m[j][k]+.1*grad;v[j][k]=.999*v[j][k]+.001*grad**2
                    p[j][k]-=.001*(m[j][k]/(1-.9**it))/(np.sqrt(v[j][k]/(1-.999**it))+1e-8)
        q=forward(p,val[0],val[1])[0];err=q-val[2]
        loss=float(np.mean(err**2*W))
        if loss<bestloss:bestloss=loss;best=[[z.copy() for z in l] for l in p]
    return best,bestloss
def predict(models,d):return np.array([forward(m,d[0],d[1])[0] for m in models])
def eligible(d):
    x,a,y,g=d
    # Match the actual release domain: current and preceding two clean,
    # valid frame/draw samples, one-watt descent.
    rows=x.reshape(-1,12,16)[:,-3:]
    return ((a[:,1]<-.30)&(a[:,1]>-.36)&(rows[:,:,0]>=.985).all(1)&
            (rows[:,:,1]>=.985).all(1)&(rows[:,:,9]>.5).all(1)&(rows[:,:,11]>.5).all(1))
def calibrate(d,p):
    mask=eligible(d);mean=p.mean(0);high=p.max(0)
    selected=None
    for threshold in (.025,.05,.075,.10,.15,.20,.25):
        ids=mask&(high[:,5]<=threshold)&(high[:,1]<=.05)&(mean[:,4]>=.012)
        n=int(ids.sum())
        if n>=100:
            rate=float(d[2][ids,5].mean())
            if rate<=.05:
                selected=dict(threshold=threshold,n=n,observed_rate=rate)
    return selected or dict(threshold=None,n=0,observed_rate=None)
def evaluate(d,p,cal):
    mean=p.mean(0);high=p.max(0);mask=eligible(d)
    threshold=cal["threshold"]
    ids=mask&(high[:,5]<=threshold)&(high[:,1]<=.05)&(mean[:,4]>=.012) if threshold is not None else np.zeros(len(mean),bool)
    return dict(rows=len(mean),eligible=int(mask.sum()),mae=np.abs(mean-d[2]).mean(0).tolist(),
        brier=float(np.mean((mean[:,5]-d[2][:,5])**2)),
        approved=int(ids.sum()),approved_event_rate=float(d[2][ids,5].mean()) if ids.any() else None,
        approved_mean_extra_bad_8=float(d[2][ids,1].mean()) if ids.any() else None,
        approved_mean_saved_draw_w=float(d[2][ids,4].mean()*15) if ids.any() else None)
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True)
    p.add_argument("--games",type=int,default=2000);p.add_argument("--epochs",type=int,default=45)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    tr=dataset(10000,a.games,"train");val=dataset(210000,160,"train");test=dataset(310000,240,"test")
    models=[]
    for seed in (17,71,123):
        model,loss=fit(tr,val,seed,a.epochs);models.append(model)
        print("RISK_MODEL",seed,loss,flush=True)
    cal=calibrate(val,predict(models,val))
    path=a.out/"risk-model.json"
    path.write_text(json.dumps(dict(schema=3,features=list(FEATURES),targets=list(TARGETS),calibration=cal,
        models=[[dict(w=w.T.tolist(),b=b.tolist()) for w,b in m] for m in models]),separators=(",",":")))
    ens=RiskEnsemble.load(path);pred=predict(models,test)
    for i in range(0,len(test[0]),max(1,len(test[0])//60)):
        x=test[0][i].reshape(12,16).tolist();a0=test[1][i].tolist()
        got=ens.predict(x,(a0[0]-a0[1]*.2)*15,a0[0]*15,a0[2]*60,a0[3]*15)
        assert np.max(np.abs(np.asarray(got["mean"])-pred[:,i].mean(0)))<4e-5
    report=dict(train_rows=len(tr[0]),validation=evaluate(val,predict(models,val),cal),
        test=evaluate(test,pred,cal),calibration=cal,parameters=sum(w.size for l in models[0] for w in l),
        scope="synthetic paired action effects; no physical validation")
    (a.out/"risk-report.json").write_text(json.dumps(report,indent=2))
    print("RISK_REPORT",json.dumps(report),flush=True)
if __name__=="__main__":main()
