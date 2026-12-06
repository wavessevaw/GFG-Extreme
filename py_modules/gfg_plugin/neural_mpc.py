"""KNG advisory MPC, research-only. No writes, no external dependencies.

Action forecasts represent a constant TDP over each horizon. This is receding
horizon selection over a small action set, not a proof of future scene behavior.
The initial deployment experiment can only veto an unsolicited legacy raise,
never override its descent, rollback, safety, ownership or pilot requests.
"""
import math
from .neural_governor import action_features,finite

ACTIONS=(-1,0,1,2)

def score(pred,delta):
    y=pred["mean"]
    s=pred["spread"]
    # Cost of performance debt outweighs APU draw and switching cost.
    # No reward for predicted FPS above cap.
    cost=0.
    for j,w in enumerate((.5,.35,.15)):
        r,p,d,minimum=y[4*j:4*j+4]
        sr,sp,_,sm=s[4*j:4*j+4]
        cost+=w*(4*max(0.,.97-r+.5*sr)**2+
                 4*max(0.,.95-p+.5*sp)**2+
                 2*max(0.,.90-minimum+.5*sm)**2+
                 .12*max(0.,d))
    return cost+.008*abs(delta)

class Advisor:
    def __init__(self,ensemble,margins):
        if len(margins)!=2 or any(len(m)!=12 for m in margins) or not all(
                finite(v) and v>=0 for m in margins for v in m):
            raise ValueError("invalid calibration")
        self.ensemble=ensemble
        self.margins=margins

    def assess(self,history,tdp,cap,age,low=4.,high=15.):
        if len(history)!=12 or not all(len(r)==16 for r in history):
            return None
        # History and sensor validity are separate. Missing information falls back.
        if not all(r[11]>.5 for r in history[-3:]) or not all(r[9]>.5 and r[10]>.5 for r in history[-2:]):
            return None
        if age<2 or not all(finite(v) for v in (tdp,cap,age,low,high)) or cap<=0:
            return None
        actions=[max(low,min(high,tdp+d)) for d in ACTIONS]
        preds=self.ensemble.predict(history,[action_features(tdp,w,cap,age) for w in actions])
        if not all(math.isfinite(v) for p in preds for v in p["mean"]+p["spread"]):
            return None
        scores=[score(p,w-tdp) for p,w in zip(preds,actions)]
        idx=min(range(4),key=lambda i:(scores[i],abs(actions[i]-tdp)))
        # Require BOTH +1 and +2 to have little possible benefit on the
        # three- and eight-second horizons. Spread alone is not confidence.
        hold=preds[1]
        upper=[]
        for i in (2,3):
            p=preds[i]
            upper.append([p["mean"][j]-hold["mean"][j]+self.margins[i-2][j]
                          +.5*(p["spread"][j]+hold["spread"][j])
                          for j in (0,1,4,5)])
        no_gain=all(v<=.035 for row in upper for v in row)
        return dict(target=actions[idx],scores=scores,upper_gain=upper,
                    no_gain=no_gain,predictions=preds)

class BoundedVeto:
    """One bounded opportunity to defer; no repeated blockade during a deficit."""
    def __init__(self):
        self.started=None
        self.used=False
        self.held=0

    def update(self,clean):
        if clean:
            self.started=None
            self.used=False

    def allow(self,now,assessment,eligible):
        if self.started is not None and now-self.started>=2:
            self.used=True
        if self.used or not eligible or not assessment or not assessment["no_gain"]:
            return True
        if self.started is None:
            self.started=now
        self.held+=1
        return False
