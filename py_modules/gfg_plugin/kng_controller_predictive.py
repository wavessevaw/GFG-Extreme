"""Phase 12: causal-time recurrence detection and short predictive leases.

Only previously observed telemetry is used. A recurrence is a hypothesis,
not foreknowledge of future workload. The Phase 11 risk model and all
underlying rollback/ownership/thermal protections remain unchanged.
"""
from collections import deque
from statistics import median
from .kng_controller_context_risk import ContextRiskController
from .neural_governor import finite

class CycleMemory:
    def __init__(self):
        self.events=deque(maxlen=6)
        self.active=False
        self.clean=0
        self.last_t=None
        self.last_w=None
        self.last_draw=None
        self.last_ratio=None
        self.misses=0

    def observe(self,t,w,draw,ratio,pace,settled):
        if self.last_t is not None and t!=self.last_t+1:
            self.clean=0
        # A power-limit change can itself produce a binding deficit. Do not
        # learn its onset as if it were an independently changing workload.
        same=self.last_w is not None and abs(w-self.last_w)<.05
        onset=(settled and same and self.clean>=3 and
               ratio<.95 and draw>=w-1.2)
        if onset and not self.active and (not self.events or t-self.events[-1][0]>=8):
            self.events.append((t,w))
            self.active=True
            self.misses=0
        if ratio>=.985 and pace>=.985:
            self.clean+=1
            if self.clean>=3:self.active=False
        else:self.clean=0
        self.last_t=t;self.last_w=w;self.last_draw=draw;self.last_ratio=ratio
        return onset

    def missing(self):
        self.clean=0;self.last_t=None;self.last_w=None
        self.last_draw=None;self.last_ratio=None

    def forecast(self,t):
        if len(self.events)<4 or self.active:return None
        ev=list(self.events)
        periods=[b[0]-a[0] for a,b in zip(ev,ev[1:])][-3:]
        p=median(periods)
        if not 10<=p<=90 or max(abs(v-p) for v in periods)>max(1.,.12*p):
            return None
        due=ev[-1][0]+p
        if t>due+3 or self.misses>=1:return None
        return due,median(w for _,w in ev[-3:])

class PredictiveController(ContextRiskController):
    predictive_raise=False
    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.cycle=CycleMemory()
        self.forecast_used=None
        self.forecast_lease=None
        self.defer_due=None
        self.defer_start=None
        self.last_predictive=-1e9

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
        if context!=self.ctx:self.reset(context,context[3])
        w=o["tdp"]
        valid=self._valid(o)
        prev=self.cycle.last_w
        if valid:
            ratio=o["real"]/o["cap"]
            self.cycle.observe(t,w,o["draw"],ratio,o["pace"],
                t-self.last_change>=3 and self.probe is None and self.undo is None)
        else:
            self.cycle.missing()
        target,reason=super().decide(t,context,o,lo,hi,hold_ceiling)
        if (hold_ceiling or context[3]=="quality" or reason in
                ("invalid-limit","safety-limit","pilot-or-quality") or
                not finite(o.get("temp")) or o["temp"]>=78):
            self.forecast_lease=None
            return target,reason
        if self.forecast_lease is not None:
            start,old,new,due,reference,seen=self.forecast_lease
            if abs(w-new)>.05:
                self.forecast_lease=None
            elif not valid:
                # Missing telemetry is not evidence that an early raise
                # was useless. Do not force a descent without observation.
                self.forecast_lease=None
                self.counts["predictive_unknown"]+=1
                return target,reason
            else:
                ratio=o["real"]/o["cap"]
                # Count a realized demand increase even when the raise
                # successfully avoided a native FPS deficit.
                seen=seen or (o["draw"]>=reference+.65 and o["draw"]>=old-.5)
                self.forecast_lease=(start,old,new,due,reference,seen)
                if target>w+.05 or ratio<.95 or o["pace"]<.95:
                    self.forecast_lease=None
                    self.counts["predictive_demand"]+=int(seen)
                    return target,reason
                if t>=due+2:
                    self.forecast_lease=None
                    if seen:
                        self.counts["predictive_demand"]+=1
                        return target,reason
                    self.cycle.misses+=1
                    self.counts["predictive_miss"]+=1
                    if (ratio>=.985 and o["pace"]>=.985 and
                            o["draw"]<=old-1.2 and self.probe is None and self.undo is None):
                        return max(lo,min(hi,old)),"predictive-loan-release"
                    return target,reason
                # Lease is at most a few seconds. Do not override recovery,
                # probe rollbacks or the independent no-response loan.
                if reason not in ("probe-rollback","probe-timeout","probe-no-data",
                    "ineffective-loan-release","loan-undo-rollback","loan-undo-monitor"):
                    return w,"predictive-lease"
        if not valid or target>w+.05 or self.probe is not None or self.undo is not None:
            return target,reason
        if reason in ("probe-rollback","probe-timeout","probe-no-data","probe-monitor",
            "ineffective-loan-release","loan-undo-rollback","loan-undo-monitor","settle"):
            return target,reason
        ratio=o["real"]/o["cap"]
        if ratio<.985 or o["pace"]<.985:return target,reason
        forecast=self.cycle.forecast(t)
        if forecast is None:return target,reason
        due,previous_w=forecast
        # A near-term predicted recurrence is an expiring decision, not a
        # global floor. One deferral per predicted event, max 3 seconds.
        if target<w-.05 and 0<=due-t<=2:
            if self.defer_due!=due:
                self.defer_due=due;self.defer_start=t
            if t-self.defer_start<3:
                self.counts["predictive_defer"]+=1
                return w,"predictive-defer"
        if not self.predictive_raise or self.forecast_used==due:
            return target,reason
        if (1<=due-t<=2 and w+1<=hi+.01 and previous_w>=w-.05 and
                self.clean_count>=4 and t-self.last_change>=4 and
                self.telemetry_debt<.15 and t-self.last_predictive>=12 and
                o["draw"]>=w-1.6 and self.quiet>=3):
            # Require both a repeated cycle and a currently narrow reserve.
            # No multi-watt speculative jump.
            self.forecast_used=due
            self._pending_prediction=(due,o["draw"])
            return min(hi,w+1),"predictive-recovery"
        return target,reason

    def applied(self,t,old,new,reason,obs):
        super().applied(t,old,new,reason,obs)
        if abs(old-new)<.05:return
        if reason=="predictive-recovery":
            due,reference=self._pending_prediction
            self.forecast_lease=(t,old,new,due,reference,False)
            self.last_predictive=t
        elif reason=="predictive-loan-release":
            self.forecast_lease=None
            self.counts["predictive_return"]+=1
        else:
            self.forecast_lease=None

class PredictiveReserveController(PredictiveController):
    predictive_raise=True
