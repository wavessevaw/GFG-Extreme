"""Schema 3: action-conditioned incremental deficit and energy forecast.
Targets are differences from a matched hold branch, not absolute FPS.
No ML runtime, hardware I/O or production integration.
"""
import json,math
from pathlib import Path
from .neural_governor import FEATURES,dense,finite,action_features

SHAPES=((192,24),(24,16),(20,16),(16,6))
TARGETS=("extra_bad_3","extra_bad_8","extra_bad_15","extra_streak_8","saved_draw_8","extra_bad_event_8")
def sigmoid(x):
    return 1/(1+math.exp(-max(-30.,min(30.,x))))

class RiskModel:
    def __init__(self,layers):
        if len(layers)!=len(SHAPES):raise ValueError("layers")
        for layer,(n,m) in zip(layers,SHAPES):
            if len(layer["w"])!=m or len(layer["b"])!=m or any(len(row)!=n for row in layer["w"]):
                raise ValueError("shape")
            if not all(finite(v) for row in layer["w"] for v in row) or not all(finite(v) for v in layer["b"]):
                raise ValueError("weights")
        self.layers=layers
    def encode(self,h):
        if len(h)!=12 or any(len(r)!=16 for r in h):raise ValueError("history")
        return dense(dense([v for row in h for v in row],self.layers[0],True),self.layers[1],True)
    def decode(self,state,a):
        if abs(a[1])<1e-8:return [0.]*6
        y=dense(dense(state+a,self.layers[2],True),self.layers[3],False)
        return y[:5]+[sigmoid(y[5])]

class RiskEnsemble:
    def __init__(self,models,cal):
        if len(models)!=3:raise ValueError("ensemble")
        self.models=models;self.cal=cal
    @classmethod
    def load(cls,path):
        d=json.loads(Path(path).read_text())
        if d["schema"]!=3 or tuple(d["features"])!=FEATURES or tuple(d["targets"])!=TARGETS:
            raise ValueError("schema")
        return cls([RiskModel(x) for x in d["models"]],d["calibration"])
    def predict(self,h,w,target,cap,age):
        a=action_features(w,target,cap,age)
        p=[m.decode(m.encode(h),a) for m in self.models]
        return dict(mean=[sum(x)/3 for x in zip(*p)],max=[max(x) for x in zip(*p)],min=[min(x) for x in zip(*p)])
