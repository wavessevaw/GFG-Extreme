"""Session-local adaptation and temporary power leases. Research only.

No device writes. Evidence is associated with a context, not a game-wide
power floor. A lease is permission to TRY one watt less, never a proof.
"""
from collections import deque
from statistics import median
from .neural_governor import finite
from .neural_mpc import SessionAdaptation

class RegimeMemory:
    def __init__(self):
        self.context=None
        self.cal=SessionAdaptation()
        self.rows=deque(maxlen=8)
        self.good={}
        self.anchor=None
        self.lease_at=None
        self.lease_blocked=False
        self.last_try=-1e9
        self.changes=0
        self.releases=0
        self.failed=0
        self.action_pending=None
        self.action_bias=[0.,0.]
        self.action_error=[.05,.05]
        self.action_count=0

    def reset(self,context):
        self.__init__()
        self.context=context

    def observe(self,t,context,tdp,obs,assessment=None):
        if context!=self.context:
            self.reset(context)
        valid=all(finite(obs.get(k)) for k in ("real","pace","draw","cap","cpu","gpu")) and obs["cap"]>0
        if not valid or (self.rows and t!=self.rows[-1][0]+1):
            self.rows.clear()
            self.cal.pending=None
            self.action_pending=None
            return
        r=obs["real"]/obs["cap"]
        row=(t,tdp,r,obs["pace"],obs["draw"],obs["cpu"],obs["gpu"])
        # Compare adjacent windows at unchanged TDP. A context jump invalidates
        # calibration, not the physical history supplied to the neural encoder.
        if len(self.rows)>=5 and all(abs(v[1]-tdp)<.05 for v in self.rows):
            old=list(self.rows)[-5:-2]
            new=list(self.rows)[-2:]+[row]
            diff=max(abs(median(x[j] for x in new)-median(x[j] for x in old))/scale
                     for j,scale in ((2,1.),(3,1.),(4,8.),(5,100.),(6,100.)))
            if diff>.25:
                self.changes+=1
                self.cal=SessionAdaptation()
                self.action_pending=None
                self.action_bias=[v*.25 for v in self.action_bias]
                self.action_error=[max(.06,v) for v in self.action_error]
                self.rows.clear()
        self.rows.append(row)
        hold=assessment["predictions"][1] if assessment else None
        self.cal.update(t,tdp,obs,hold)
        if self.action_pending:
            started,target,pred,values=self.action_pending
            if abs(tdp-target)>.05 or t-started!=len(values)+1 or t-started>4:
                self.action_pending=None
            else:
                values.append((r,obs["pace"]))
                if len(values)==3:
                    for j in range(2):
                        residual=sum(x[j] for x in values)/3-pred[j]
                        self.action_bias[j]=max(-.08,min(.08,.85*self.action_bias[j]+.15*residual))
                        self.action_error[j]=max(.015,min(.3,.85*self.action_error[j]+.15*abs(residual)))
                    self.action_count+=1
                    self.action_pending=None
        q=list(self.rows)[-6:]
        if len(q)==6 and all(abs(x[1]-tdp)<.05 and x[2]>=.985 and x[3]>=.99 for x in q):
            self.good[round(tdp,1)]=t
        self.good={w:at for w,at in self.good.items() if t-at<=120}
        if self.anchor is not None and (tdp<=self.anchor+.05 or t-self.lease_at>120):
            self.anchor=None
            self.lease_blocked=False

    def on_raise(self,t,old,new,assessment):
        if not all(finite(v) for v in (old,new)) or new<=old+.45:
            return
        if self.anchor is None and round(old,1) in self.good:
            self.anchor=old
            self.lease_at=t
            self.lease_blocked=False
        # Do not renew a failed lease by repeated raises in the same episode.
        if assessment:
            idx=2 if abs(new-old-1)<.1 else 3 if abs(new-old-2)<.1 else None
            if idx is not None:
                self.action_pending=(t,new,list(assessment["predictions"][idx]["mean"][:2]),[])
        self.rows.clear()

    def on_rollback(self):
        if self.anchor is not None:
            self.lease_blocked=True
            self.failed+=1
        self.action_pending=None
        self.rows.clear()

    def can_release(self,t,tdp,assessment):
        if self.anchor is None or self.lease_blocked or t-self.last_try<8 or not assessment:
            return False
        if tdp-1<self.anchor-.05 or len(self.rows)<4:
            return False
        q=list(self.rows)[-4:]
        if not all(abs(r[1]-tdp)<.05 and r[2]>=.985 and r[3]>=.99 and tdp-r[4]>=1.4 for r in q):
            return False
        down,hold=assessment["predictions"][:2]
        risk=max(hold["mean"][j]-down["mean"][j]+.5*(down["spread"][j]+hold["spread"][j])
                 for j in (0,1,4,5))
        floor=min(down["mean"][j]+self.cal.bias[j%4]+.5*self.action_bias[j%4]
                  for j in (0,1,4,5))
        # A previously observed point and a clean, low-draw recovery justify
        # a bounded probe, not a blind jump or an indefinite clamp.
        return risk<=.08 and floor>=.91 and max(self.cal.error[:2])<=.14

    def mark_release(self,t):
        self.last_try=t
        self.releases+=1

    def transient(self,assessment,history):
        if self.cal.transient(assessment,history):
            return True
        if not assessment or len(self.rows)<3:
            return False
        # Only a short defer, never block an actual power-limited deficit.
        q=list(self.rows)[-3:]
        if not all(x[2]<.93 and x[1]-x[4]>=1.8 for x in q):
            return False
        hold,up=assessment["predictions"][1],assessment["predictions"][3]
        observed_correction=min(0.,min(self.action_bias)) if self.action_count>=3 else 0.
        gain=max(up["mean"][j]-hold["mean"][j]+observed_correction+
                 .5*(up["spread"][j]+hold["spread"][j]) for j in (0,1,4,5))
        return gain<=.04 and max(self.action_error)<=.14
