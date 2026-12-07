"""Calibrate a single existing risk-network on a separate validation split.
Compare inference time on the same histories; not a physical Deck benchmark.
"""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
from sandbox.kng_risk_train import dataset,calibrate,evaluate
from gfg_plugin.kng_risk import RiskEnsemble
from gfg_plugin.neural_governor import action_features

class SingleRisk:
    def __init__(self,model,cal):
        self.models=[model];self.cal=cal
    @classmethod
    def load(cls,path,calpath):
        e=RiskEnsemble.load(path)
        return cls(e.models[0],json.loads(Path(calpath).read_text()))
    def predict(self,h,w,target,cap,age):
        m=self.models[0]
        y=m.decode(m.encode(h),action_features(w,target,cap,age))
        return dict(mean=y,max=y,min=y)

def run_predictions(model,d):
    x,a,_,_=d
    return np.array([model.decode(model.encode(row.reshape(12,16).tolist()),act.tolist()) for row,act in zip(x,a)],dtype=np.float32)[None,:,:]

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    full=RiskEnsemble.load(a.out/"risk-model.json")
    val=dataset(220000,160,"train");test=dataset(320000,160,"test")
    vp=run_predictions(full.models[0],val);tp=run_predictions(full.models[0],test)
    cal=calibrate(val,vp)
    (a.out/"risk-single-calibration.json").write_text(json.dumps(cal))
    single=SingleRisk(full.models[0],cal)
    h=val[0][0].reshape(12,16).tolist()
    timings={}
    for name,e in (("ensemble",full),("single",single)):
        times=[]
        for _ in range(5):
            start=time.perf_counter()
            for i in range(250):e.predict(h,10.,9.,30.,5.)
            times.append((time.perf_counter()-start)/250*1000)
        timings[name]=float(np.median(times))
    report=dict(calibration=cal,test=evaluate(test,tp,cal),inference_ms=timings,
                scope="CI Python runtime, not Steam Deck power or latency")
    (a.out/"risk-single-report.json").write_text(json.dumps(report,indent=2))
    print("SINGLE_REPORT",json.dumps(report),flush=True)
if __name__=="__main__":main()
