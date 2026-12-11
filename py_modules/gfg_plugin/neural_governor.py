"""KNG research inference. No device I/O, no ML runtime, no actuator.
Input contract: 12 chronological rows, each 16 normalized features; 4 action features.
Output contract: for each horizon (3,8,15 seconds), mean native FPS / cap,
mean pace, mean APU draw / 15 W, minimum native FPS / cap.
Predictions are not safety guarantees. No production controller imports this module.
"""
import json
import math
from operator import mul
from pathlib import Path

HORIZONS=(3,8,15)
SHAPES=((192,16),(16,12),(16,12),(12,12))
FEATURES=("native_ratio","pace","tdp_norm","draw_norm","cpu_busy","gpu_busy",
          "temp_norm","cap_norm","fg_fault","draw_valid","sensor_valid","frame_valid",
          "since_write","launch_age","multiplier","sample_gap")

def clip(x,lo=0.,hi=1.):
    return min(hi,max(lo,x))

def finite(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)

def features(*,real,pace,tdp,draw,cpu,gpu,temp,cap,fault,age,launch,mult,gap):
    if not finite(cap) or cap<=0 or not finite(tdp):
        raise ValueError("invalid operating point")
    frame=finite(real) and real>=0 and finite(pace) and 0<=pace<=1
    dv=finite(draw) and draw>=0
    sv=finite(cpu) and finite(gpu) and 0<=cpu<=100 and 0<=gpu<=100
    return [clip(real/cap,0,1.3) if frame else 0.,clip(pace) if frame else 0.,
            clip(tdp/15,0,1.5),clip(draw/15,0,1.5) if dv else 0.,
            cpu/100 if sv else 0.,gpu/100 if sv else 0.,
            clip(temp/100) if finite(temp) else 0.,clip(cap/60,0,1.5),
            clip(fault) if finite(fault) else 0.,float(dv),float(sv),float(frame),
            clip(age/15),clip(launch/180),clip(mult/3,0,1.5),clip(gap/2.5)]

def action_features(current,target,cap,age):
    return [clip(target/15,0,1.5),clip((target-current)/3,-1,1),
            clip(cap/60,0,1.5),clip(age/15)]

def dense(x,layer,relu):
    y=[sum(map(mul,x,w))+b for w,b in zip(layer["w"],layer["b"])]
    return [max(0.,v) for v in y] if relu else y

class Predictor:
    def __init__(self,layers):
        if len(layers)!=4:
            raise ValueError("wrong number of layers")
        for l,(n,m) in zip(layers,SHAPES):
            if len(l["w"])!=m or len(l["b"])!=m or any(len(w)!=n for w in l["w"]):
                raise ValueError("invalid layer dimensions")
            if not all(finite(v) for row in l["w"] for v in row) or not all(finite(v) for v in l["b"]):
                raise ValueError("nonfinite model")
        self.layers=layers

    def encode(self,history):
        if len(history)!=12 or any(len(r)!=16 for r in history):
            raise ValueError("invalid history")
        x=[v for r in history for v in r]
        if not all(finite(v) for v in x):
            raise ValueError("invalid input")
        return dense(dense(x,self.layers[0],True),self.layers[1],True)

    def decode(self,state,action):
        if len(action)!=4 or not all(finite(v) for v in action):
            raise ValueError("invalid action")
        return dense(dense(state+action,self.layers[2],True),self.layers[3],False)

class Ensemble:
    def __init__(self,models):
        if len(models)!=3:
            raise ValueError("three models required")
        self.models=models

    @classmethod
    def load(cls,path):
        d=json.loads(Path(path).read_text())
        if d["schema"]!=1 or tuple(d["features"])!=FEATURES or tuple(d["horizons"])!=HORIZONS:
            raise ValueError("incompatible model")
        return cls([Predictor(m) for m in d["models"]])

    def predict(self,history,actions):
        states=[m.encode(history) for m in self.models]
        out=[]
        for a in actions:
            ys=[m.decode(s,a) for m,s in zip(self.models,states)]
            out.append({"mean":[sum(v)/3 for v in zip(*ys)],
                        "spread":[max(v)-min(v) for v in zip(*ys)]})
        return out
