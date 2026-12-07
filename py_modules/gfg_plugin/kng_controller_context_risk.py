"""Phase 11: state-conditioned failed-probe leases and direct action risk.
The new network has no absolute-FPS forecast; its inputs and output schema
are independent of Phase 4. Ablation uses identical state-memory policy.
"""
from collections import deque
from .kng_controller_trust import TrustRegionController
from .neural_governor import finite

class ContextRiskController(TrustRegionController):
    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.failed_contexts=deque(maxlen=12)
        self.context_trial=None
        self.risk_veto_since=None
        self.risk_veto_w=None

    def _predict(self,o,lo,hi):
        # Do not accidentally use the old absolute-forecast interface.
        return None

    def _state(self,o):
        if not self._valid(o):return None
        return (o["tdp"],o["draw"],o["real"]/o["cap"],o["pace"],
                o["cpu"] if finite(o.get("cpu")) else None,
                o["gpu"] if finite(o.get("gpu")) else None)

    @staticmethod
    def _similar(a,b):
        if a is None or b is None:return False
        if abs(a[0]-b[0])>.55 or abs(a[1]-b[1])>1.0 or abs(a[2]-b[2])>.06 or abs(a[3]-b[3])>.06:
            return False
        return all(x is not None and y is not None and abs(x-y)<=20 for x,y in zip(a[4:],b[4:]))

    def _blocked(self,t,state,target):
        self.failed_contexts=deque((r for r in self.failed_contexts if t<r[0]),maxlen=12)
        return any(target<=r[1]+.05 and self._similar(state,r[2]) for r in self.failed_contexts)

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
        if context!=self.ctx:self.reset(context,context[3])
        w=o["tdp"]
        target,reason=super().decide(t,context,o,lo,hi,hold_ceiling)
        if (not self._valid(o) or hold_ceiling or context[3]=="quality" or reason in
                ("invalid-limit","safety-limit","pilot-or-quality","probe-rollback","probe-timeout",
                 "probe-no-data","probe-monitor","settle","ineffective-loan-release",
                 "loan-undo-rollback","loan-undo-monitor","loan-return-accepted") or
                self.probe is not None or self.undo is not None or target>w+.05):
            self.risk_veto_since=None
            return target,reason
        state=self._state(o)
        clean=state[2]>=.985 and state[3]>=.985
        if not clean:
            self.risk_veto_since=None;return target,reason
        if target<w-.05 and self._blocked(t,state,target):
            self.counts["context_retry_avoided"]+=1
            self.risk_veto_since=None
            return w,"context-failure-hold"
        if not self.ensemble or len(self.hist)!=12 or t<self.block_until:
            return target,reason
        if not all(r[9]>.5 and r[11]>.5 for r in list(self.hist)[-3:]):
            return target,reason
        # Network can defer a risky ordinary trial briefly, never permanently.
        if target<w-.05 and w-target<=2.05:
            p=self.ensemble.predict(list(self.hist),w,target,o["cap"],o["age"])
            high=p["max"];mean=p["mean"]
            if high[5]>.65 and mean[1]>.10:
                if self.risk_veto_since is None or self.risk_veto_w!=w:
                    self.risk_veto_since=t;self.risk_veto_w=w
                if t-self.risk_veto_since<4:
                    self.counts["risk_veto"]+=1;return w,"risk-defer"
            return target,reason
        # Early one-watt descent only in the independently calibrated domain.
        # The same failed-point/thermal/settling constraints as normal apply.
        threshold=self.ensemble.cal.get("threshold")
        if (threshold is None or w-1<lo or self.clean_count<5 or self.quiet<5 or
                t-self.last_change<max(5,round(self.settle_hint)) or self.telemetry_debt>.20 or
                max(self.volatility,self.failure_pressure)>.45 or
                self.failed_floor and w-1<=self.failed_floor[0]+.10):
            return target,reason
        q=list(self.rows)[-4:]
        if len(q)<4 or not all(abs(r[1]-w)<.05 and r[2]>=.985 and r[3]>=.985 for r in q):
            return target,reason
        if w-max(r[4] for r in q)<1.4 or self._blocked(t,state,w-1):
            return target,reason
        p=self.ensemble.predict(list(self.hist),w,w-1,o["cap"],o["age"])
        if p["max"][5]<=threshold and p["max"][1]<=.05 and p["mean"][4]>=.012:
            return w-1,"risk-model-release"
        return target,reason

    def applied(self,t,old,new,reason,obs):
        prior=self.context_trial
        super().applied(t,old,new,reason,obs)
        if abs(new-old)<.05:return
        self.risk_veto_since=None
        if reason=="probe-rollback" and prior and self._valid(obs):
            at,failed,state=prior
            # Repeated adverse outcomes in the same operating state extend
            # only that state's lease. Missing-data/timeouts aren't evidence.
            match=[r for r in self.failed_contexts if abs(r[1]-failed)<.10 and self._similar(state,r[2])]
            count=min(4,1+max((r[3] for r in match),default=0))
            self.failed_contexts=deque((r for r in self.failed_contexts if r not in match),maxlen=12)
            self.failed_contexts.append((t+min(120,20*2**(count-1)),failed,state,count))
            self.counts["context_failure_recorded"]+=1
        self.context_trial=None
        if new<old and reason.endswith("release") and reason!="ineffective-loan-release":
            state=self._state(obs)
            if state is not None:self.context_trial=(t,new,state)
