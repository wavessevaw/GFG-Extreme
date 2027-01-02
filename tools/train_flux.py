"""Reproduce the initial one-watt risk prior. numpy only, not a Deck power model.
Run with OPENBLAS_NUM_THREADS=1. The runtime has no numerical dependencies.
"""
import json
from pathlib import Path
import numpy as np


def scenarios(n, seed):
    r = np.random.default_rng(seed)
    # A software stress distribution, with both compute-limited and capped draws.
    limit = r.uniform(6, 15, n)
    cap = r.choice([25, 27, 30, 35, 40, 45], n)
    floor = cap * r.choice([.90, .96, .97], n)
    margin = r.uniform(-.1, 2.6, n)
    draw = np.minimum(limit, limit - margin)
    cpu_bound = r.uniform(size=n) < .24
    variance = r.uniform(0, .75, n)
    native = np.minimum(cap, floor + r.uniform(-.15, 3.9, n))
    pace = r.uniform(.89, 1, n)
    active = np.where(cpu_bound, r.uniform(.01, .16, n), r.uniform(.22, .9, n))
    loss = np.clip((draw - limit + 1) / draw, 0, 1)
    after = native * (1 - loss)**active + r.normal(size=n)*(.12+variance)
    swing = r.uniform(-.15, .55, n) * loss + r.normal(0, .007, n)
    y = (after < floor) | (native - after > 1.6) | (pace - swing < np.maximum(.90, pace-.03))
    inputs = np.stack([(native-floor)/3, (pace-.90)*10, variance,
                       (limit-draw)/2, 10/limit, cap/45], axis=1)
    return inputs, y.astype(float)[:,None]


def train():
    x,y = scenarios(32768, 7184)
    r = np.random.default_rng(907)
    a = [r.normal(0,.35,(6,10)), np.zeros(10), r.normal(0,.35,(10,1)), np.zeros(1)]
    m,v = [np.zeros_like(k) for k in a],[np.zeros_like(k) for k in a]
    # Adam on binary cross entropy. 81 scalar parameters.
    for t in range(1,1801):
        ids=r.integers(len(x),size=384)
        u=x[ids]
        h=np.tanh(u@a[0]+a[1])
        d=(1/(1+np.exp(-h@a[2]-a[3]))-y[ids])/len(u)
        g=(d@a[2].T)*(1-h*h)
        for i,k in enumerate([u.T@g, g.sum(0), h.T@d, d.sum(0)]):
            m[i]=.9*m[i]+.1*k
            v[i]=.999*v[i]+.001*k*k
            a[i]-=.012*(m[i]/(1-.9**t))/(np.sqrt(v[i]/(1-.999**t))+1e-8)
    x,y=scenarios(8192, 16381)
    p=1/(1+np.exp(-np.tanh(x@a[0]+a[1])@a[2]-a[3]))
    print('Synthetic holdout Brier / constant',np.mean((p-y)**2),np.var(y))
    return dict(w=a[0].T.round(7).tolist(), b=a[1].round(7).tolist(),
                out=a[2].ravel().round(7).tolist(), bias=round(float(a[3][0]),7))


if __name__ == '__main__':
    target = Path(__file__).resolve().parents[1]/'py_modules/gfg_plugin/flux_weights.py'
    target.write_text('# Rebuild with tools/train_flux.py\nMODEL = '+json.dumps(train(),indent=2)+'\n')
