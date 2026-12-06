"""Factorized KNG model: hold forecast plus signed action response.

Schema 2. A zero-watt action has exactly zero treatment effect, even at a
clamped hardware limit. No I/O or device-control dependency.
"""
import json
from pathlib import Path
from .neural_governor import FEATURES,HORIZONS,finite,dense

SHAPES=((192,24),(24,16),(16,12),(20,16),(16,12))

class FactorizedModel:
    def __init__(self,layers):
        if len(layers)!=len(SHAPES):
            raise ValueError("invalid factorized layers")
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
        latent=dense(dense(x,self.layers[0],True),self.layers[1],True)
        return latent,dense(latent,self.layers[2],False)

    def decode(self,state,a):
        if len(a)!=4 or not all(finite(v) for v in a):
            raise ValueError("invalid action")
        latent,hold=state
        delta=3*a[1]
        if abs(delta)<1e-8:
            return hold[:]
        response=dense(dense(latent+a,self.layers[3],True),self.layers[4],False)
        return [v+delta*r for v,r in zip(hold,response)]

class FactorizedEnsemble:
    def __init__(self,models):
        if len(models)!=3:
            raise ValueError("expected three independent models")
        self.models=models

    @classmethod
    def load(cls,path):
        d=json.loads(Path(path).read_text())
        if d["schema"]!=2 or tuple(d["features"])!=FEATURES or tuple(d["horizons"])!=HORIZONS:
            raise ValueError("incompatible model")
        return cls([FactorizedModel(m) for m in d["models"]])

    def predict(self,history,actions):
        states=[m.encode(history) for m in self.models]
        out=[]
        for a in actions:
            ys=[m.decode(s,a) for m,s in zip(self.models,states)]
            out.append(dict(mean=[sum(v)/3 for v in zip(*ys)],
                            spread=[max(v)-min(v) for v in zip(*ys)]))
        return out
