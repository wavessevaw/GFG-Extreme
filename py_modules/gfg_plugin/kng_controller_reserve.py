"""KNG Phase 9: adaptive reserve in watts and reversible no-response loans.

The reserve is measured draw plus a risk-dependent margin, not an estimate of
uncensored demand. Every descent is still a reversible experiment. Separate
arms isolate reserve scheduling and nonbinding recovery loan return.
No production device I/O; no guarantees from synthetic forecasts.
"""
from collections import deque
from statistics import median
from .kng_controller_volatility import VolatilityController
from .neural_governor import finite

class ReserveController(VolatilityController):
    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.draw_steps=deque(maxlen=10)
        self.reserve_w=1.
        self.reserve_target=None

    def _observe_volatility(self,t,o):
        prev=self.last_observation
        if (self._valid(o) and prev is not None and t==prev[0]+1 and
                abs(o["tdp"]-prev[1])<.05 and t-self.last_change>=2):
            # Same-cap draw delta. Retain upward bursts for a short window;
            # never attribute an actuator settling transient to the workload.
            prior_draw=prev[1]-prev[2][2]
            self.draw_steps.append((t,max(0.,o["draw"]-prior_draw)))
        while self.draw_steps and t-self.draw_steps[0][0]>20:
            self.draw_steps.popleft()
        super()._observe_volatility(t,o)

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
        target,reason=super().decide(t,context,o,lo,hi,hold_ceiling)
        self.reserve_target=None
        if not self._valid(o) or hold_ceiling or context[3]=="quality" or reason in (
                "invalid-limit","safety-limit","pilot-or-quality","probe-rollback",
                "probe-timeout","probe-no-data","probe-monitor","settle"):
            return target,reason
        w=o["tdp"]
        if o["real"]/o["cap"]<.985 or o["pace"]<.985 or self.probe is not None:
            return target,reason
        if w<=lo+.05 or t<self.block_until or self.clean_count<3:
            return w,"reserve-hold"
        q=list(self.rows)[-4:]
        if len(q)<3 or not all(abs(r[1]-w)<.05 and r[2]>=.985 and r[3]>=.985 for r in q):
            return w,"reserve-evidence"
        risk=max(self.volatility,self.failure_pressure,self.telemetry_debt)
        # High volatility costs a limited number of watts, not a long,
        # unconditional residence at the current high limit.
        bursts=sorted(v for _,v in self.draw_steps)
        burst=bursts[int(.8*(len(bursts)-1))] if bursts else 0.
        self.reserve_w=max(.70,min(2.35,.70+1.10*risk+.70*burst))
        measured=max(r[4] for r in q)
        self.reserve_target=min(hi,max(lo,measured+self.reserve_w))
        floor=self.failed_floor[0]+.10 if self.failed_floor else lo
        required=max(lo,floor,self.reserve_target)
        # Use the largest verified integer step above the reserve estimate.
        # Wait only for enough fresh samples, not the full volatility dwell.
        if self.clean_count>=4 and self.quiet>=4:
            for delta in (2.,1.):
                nxt=max(lo,w-delta)
                if nxt>=required-.01 and nxt<w-.45:
                    if delta>1. and (self.telemetry_debt>.25 or self.failure_pressure>.75):
                        continue
                    return nxt,"adaptive-reserve-release"
        # A neural forecast can make a small measured-reserve exception,
        # but cannot enlarge the step or cross a failed point.
        if (self.last_prediction and self.clean_count>=4 and self.quiet>=4 and
                self.telemetry_debt<.20 and risk<.55 and w-1>=floor-.01 and
                w-1>=self.reserve_target-.35 and w-measured>=1.15):
            _,ps=self.last_prediction
            down=ps[0];effects=down.get("effect_min")
            if effects is not None:
                loss=max(0.,max(-effects[j] for j in (0,1,4,5)))
                lower=min(down["mean"][0]+self.hold_bias[0],
                          down["mean"][1]+self.hold_bias[1],down["mean"][3])
                if loss<=.030 and lower>=.95 and max(self.action_error)<.12:
                    return max(lo,w-1),"neural-reserve-release"
        # Retain finite periodic discovery even if measured draw tracks the
        # power limit. Draw is not a direct measurement of minimum TDP.
        if self.clean_count>=18+round(10*risk) and t-self.last_change>=18:
            nxt=max(lo,w-1)
            if nxt>=floor-.01:return nxt,"periodic-release"
        return w,"reserve-hold"

class ReserveResponseController(ReserveController):
    """Add a distinct experiment: return an ineffective nonbinding +1 W loan.

    Compare against the already-degraded post-raise operating point; normal
    cap-based downward rollback would immediately undo this experiment.
    A worsening deficit, binding draw, missing telemetry or timeout restores
    the pre-return point. Context/thermal/pilot always take precedence.
    """
    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.loan=None
        self.undo=None
        self.loan_retry_at=-1e9
        self.loan_baseline=None

    @staticmethod
    def _sensors(o):
        return all(finite(o.get(k)) and 0<=o[k]<=100 for k in ("cpu","gpu"))

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
        if context!=self.ctx:
            self.reset(context,context[3])
        target,reason=super().decide(t,context,o,lo,hi,hold_ceiling)
        w=o["tdp"]
        if (hold_ceiling or context[3]=="quality" or reason in
                ("invalid-limit","safety-limit","pilot-or-quality") or
                not finite(o.get("temp")) or o["temp"]>=78):
            self.loan=None;self.undo=None
            return target,reason
        valid=self._valid(o)
        if self.undo is not None:
            high,low,started,reference,rows=self.undo
            if abs(w-low)>.05:
                self.undo=None
                return target,reason
            if not valid:
                return min(hi,high),"loan-undo-rollback"
            ratio=o["real"]/o["cap"];pace=o["pace"]
            # Never delay a binding recovery while validating an undo.
            if (ratio<reference[0]-.035 or pace<reference[1]-.035 or
                    (ratio<.95 and o["draw"]>=w-1.0)):
                return min(hi,max(high,target)),"loan-undo-rollback"
            if t-started!=len(rows)+1 or t-started>4:
                return min(hi,high),"loan-undo-rollback"
            rows.append((ratio,pace))
            if len(rows)>=3:
                self.undo=None;self.counts["loan_return_accepted"]+=1
                self.loan_retry_at=max(self.loan_retry_at,t+12)
                return w,"loan-return-accepted"
            return w,"loan-undo-monitor"
        if not valid:
            self.loan=None
            return target,reason
        ratio=o["real"]/o["cap"];pace=o["pace"];draw=o["draw"]
        binding=draw>=w-1.2
        if binding and ratio<.95:
            self.loan=None
            return target,reason
        if self.loan is not None:
            started,old,new,pre,rows=self.loan
            if abs(w-new)>.05 or t-started!=len(rows)+1 or t-started>4 or not self._sensors(o):
                self.loan=None
            else:
                rows.append((ratio,pace,draw,o["cpu"],o["gpu"]))
                if len(rows)==3:
                    self.loan=None
                    mean=[sum(x[j] for x in rows)/3 for j in range(2)]
                    stable=all(max(x[j] for x in rows)-min(x[j] for x in rows)<=tol
                               for j,tol in ((0,.08),(1,.08),(2,.75),(3,20.),(4,20.)))
                    no_gain=mean[0]-pre[0]<.02 and mean[1]-pre[1]<.02
                    sensor_match=all(abs(median(x[j] for x in rows)-pre[j])<=20. for j in (3,4))
                    if (stable and no_gain and sensor_match and ratio<.95 and
                            max(x[2] for x in rows)<=old-1.2 and old>=lo and
                            self.telemetry_debt<.25 and self.probe is None):
                        self.loan_baseline=(min(x[0] for x in rows),min(x[1] for x in rows))
                        return old,"ineffective-loan-release"
        # A bounded retry deadline applies only to optional nonbinding
        # raises. Binding recovery, pilot and thermal bypass it.
        if (t<self.loan_retry_at and not binding and target>w+.05 and
                reason in ("neural-recovery","bounded-fallback")):
            return w,"loan-retry-hold"
        return target,reason

    def applied(self,t,old,new,reason,obs):
        super().applied(t,old,new,reason,obs)
        if abs(old-new)<.05:return
        if reason=="ineffective-loan-release":
            self.loan=None
            self.probe=None
            self.pending=None
            self.undo=(old,new,t,self.loan_baseline,[])
            self.loan_baseline=None
            self.loan_retry_at=t+12
            return
        if reason=="loan-undo-rollback":
            self.undo=None;self.loan=None;self.pending=None;self.probe=None
            self.loan_retry_at=t+18
            return
        self.loan=None
        self.undo=None
        if (new>old+.45 and new-old<=1.05 and self._valid(obs) and self._sensors(obs) and
                reason in ("neural-recovery","bounded-fallback") and obs["draw"]<=old-1.8 and
                obs["real"]/obs["cap"]<.95):
            pre=(obs["real"]/obs["cap"],obs["pace"],obs["draw"],obs["cpu"],obs["gpu"])
            self.loan=(t,old,new,pre,[])
