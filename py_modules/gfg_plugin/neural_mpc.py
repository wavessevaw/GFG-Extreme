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

class SessionAdaptation:
    """Bounded online hold-model calibration, no gradient training or persistence.
    Only a completed unchanged-power horizon is compared with its forecast.
    This is prediction calibration, not causal identification of game load.
    """
    def __init__(self):
        self.pending=None
        self.bias=[0.,0.,0.]
        self.error=[.04,.04,.05]
        self.count=0

    def reset(self):
        self.__init__()

    def update(self,now,tdp,obs,hold=None):
        valid=(finite(obs.get("real")) and finite(obs.get("pace")) and
               finite(obs.get("draw")) and finite(obs.get("cap")) and obs["cap"]>0)
        if not valid:
            self.pending=None
            return
        y=(obs["real"]/obs["cap"],obs["pace"],obs["draw"]/15)
        if self.pending is not None:
            start,w,forecast,rows=self.pending
            if abs(w-tdp)>.05 or now-start>3 or now-start!=len(rows)+1:
                self.pending=None
            else:
                rows.append(y)
                if len(rows)==3:
                    for j in range(3):
                        err=sum(r[j] for r in rows)/3-forecast[j]
                        self.bias[j]=max(-.08,min(.08,.9*self.bias[j]+.1*err))
                        self.error[j]=max(.01,min(.25,.9*self.error[j]+.1*abs(err)))
                    self.count+=1
                    self.pending=None
        if self.pending is None and hold is not None:
            self.pending=(now,tdp,list(hold["mean"][:3]),[])

    def can_release(self,assessment,history):
        if not assessment or len(history)!=12:
            return False
        q=history[-6:]
        if not all(r[9]>.5 and r[11]>.5 and r[0]>=.985 and r[1]>=.99 for r in q):
            return False
        if any((r[2]-r[3])*15<1.6 for r in q[-3:]):
            return False
        down,hold=assessment["predictions"][:2]
        # Prioritize the *difference* from hold. The calibrated absolute
        # lower forecast is an extra safeguard, not a gate on legacy search.
        risk=max(hold["mean"][j]-down["mean"][j]+.5*down["spread"][j] for j in (0,1,4,5))
        floor=min(down["mean"][j]+self.bias[j%4] for j in (0,1,4,5))
        return risk<.06 and floor>=.91 and max(self.error[:2])<.12

    def transient(self,assessment,history):
        if not assessment or len(history)!=12:
            return False
        # For a bounded 2-second defer only, reject optimistic neural gain
        # when both models and measured low draw agree. Never veto binding
        # load or a rollback. A shared blind spot remains possible.
        h=history[-1]
        if h[9]<.5 or h[11]<.5 or (h[2]-h[3])*15<1.8:
            return False
        hold=assessment["predictions"][1]
        up=assessment["predictions"][3]
        gain=max(up["mean"][j]-hold["mean"][j]+.5*(up["spread"][j]+hold["spread"][j]) for j in (0,1,4,5))
        return gain<.04 and max(self.error[:2])<.12
