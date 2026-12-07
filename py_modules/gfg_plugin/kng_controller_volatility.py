"""KNG Phase 8: volatility-conditioned reversible exploration.
No hardware I/O; research controller only. Phase 7's thermal, pilot,
rollback and binding-recovery decisions retain priority.

Neural decisions are optional interventions on an identical deterministic
policy. The network cannot veto ordinary bounded exploration indefinitely.
"""
from collections import deque
from statistics import median
from .kng_controller_adaptive import AdaptiveController
from .neural_governor import finite

class VolatilityController(AdaptiveController):
    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.volatility=0.
        self.failure_pressure=0.
        self.last_observation=None
        self.quiet=0
        self.telemetry_debt=0.
        self.probe_signature=None
        self.raise_signature=None
        self.response_records=deque(maxlen=8)

    @staticmethod
    def _signature(o):
        return (o["real"]/o["cap"],o["pace"],o["tdp"]-o["draw"],
                o["cpu"] if finite(o.get("cpu")) else None,
                o["gpu"] if finite(o.get("gpu")) else None)

    def _observe_volatility(self,t,o):
        valid=self._valid(o)
        prev=self.last_observation
        self.volatility*=.91
        self.telemetry_debt*=.91
        if not valid:
            self.quiet=0
            self.telemetry_debt=min(1.,self.telemetry_debt+.30)
            self.last_observation=None
            return
        w=o["tdp"]
        sig=self._signature(o)
        clean=sig[0]>=.985 and sig[1]>=.985
        if clean:
            self.failure_pressure*=.93
        if prev is None or t!=prev[0]+1 or abs(w-prev[1])>.05:
            self.quiet=1 if clean else 0
        else:
            old=prev[2]
            # A change in wattage is not treated as an exogenous shock.
            # Ignore measured settling for two seconds after our own write.
            if t-self.last_change>=2:
                shock=max(abs(sig[0]-old[0])*2.,
                          abs(sig[1]-old[1])*1.25,
                          abs(sig[2]-old[2])/3.)
                self.volatility=min(1.,max(self.volatility,.75*shock))
            steady=clean and old[0]>=.985 and old[1]>=.985 and abs(sig[2]-old[2])<=.65
            self.quiet=self.quiet+1 if steady else (1 if clean else 0)
        if not clean:
            self.quiet=0
        self.last_observation=(t,w,sig)

    def _matching_response(self,t,o):
        s=self._signature(o)
        matches=[]
        for at,pre,delta,gain in self.response_records:
            if t-at>60 or abs(s[0]-pre[0])>.15 or abs(s[1]-pre[1])>.20 or abs(s[2]-pre[2])>1.5:
                continue
            if any(a is not None and b is not None and abs(a-b)>25 for a,b in zip(s[3:],pre[3:])):
                continue
            matches.append(gain/max(.5,delta))
        return median(matches) if len(matches)>=2 else None

    def _calibrate(self,t,o):
        pending=self.pending
        sig=self.raise_signature
        # The base method checks timestamps, actual verified wattage and
        # completeness of the response window. Capture only that same window.
        completed=(pending is not None and self._valid(o) and
                   abs(pending[1]-o["tdp"])<=.05 and
                   t-pending[0]==len(pending[4])+1 and len(pending[4])==2)
        if completed and sig and sig[0]==pending[0] and self.volatility<.45:
            values=pending[4]+[(o["real"]/o["cap"],o["pace"])]
            # Reject rapidly changing post-action trajectories. This remains
            # observational feedback, not identification of a causal effect.
            if max(r[0] for r in values)-min(r[0] for r in values)<.12:
                observed=sum(r[0] for r in values)/3-sig[1][0]
                self.response_records.append((t,sig[1],sig[2],observed))
        super()._calibrate(t,o)
        if self.pending is None:self.raise_signature=None

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
        if context!=self.ctx:
            self.reset(context,context[3])
        self._observe_volatility(t,o)
        target,reason=super().decide(t,context,o,lo,hi,hold_ceiling)
        w=o["tdp"]
        if not self._valid(o) or hold_ceiling or context[3]=="quality" or reason in (
                "invalid-limit","safety-limit","pilot-or-quality","probe-rollback",
                "probe-timeout","probe-no-data","probe-monitor","settle"):
            return target,reason
        ratio=o["real"]/o["cap"]
        if target>w+.05:
            if reason!="neural-recovery":
                return target,reason
            # No interference with binding emergency or ordinary diagnostic
            # fallback. A neural early raise needs a consistent paired gain.
            pred=self.last_prediction
            if pred:
                _,ps=pred
                up=ps[2]
                indices=(0,4) if ratio<.95 else (1,5)
                gain=min(up.get("effect_min",[0.]*12)[j] for j in indices)
                response=self._matching_response(t,o)
                if gain<.012 or (response is not None and response<.01 and gain<.045):
                    if ratio<.95 and self.bad_since is not None and t-self.bad_since>=5:
                        return min(hi,w+1),"bounded-fallback"
                    return w,"uncertain-neural-raise"
            return target,reason
        if ratio<.985 or o["pace"]<.985 or self.probe is not None or w<=lo+.05:
            return target,reason
        if self.clean_count<3 or t<self.block_until or t-self.last_change<2:
            return w,"release-settle"
        q=list(self.rows)[-4:]
        if len(q)<3 or not all(abs(r[1]-w)<.05 and r[2]>=.985 and r[3]>=.985 for r in q):
            return w,"release-evidence"
        headroom=min(w-r[4] for r in q)
        # Risk memory spans power writes and is allowed to decay only over
        # observed time; failed probes add a second, slower source of risk.
        risk=min(1.,max(self.volatility,self.failure_pressure,self.telemetry_debt))
        dwell=4+round(10*risk)
        floor=self.failed_floor[0] if self.failed_floor else -1.
        one=max(lo,w-1)
        if one<=floor+.05:return w,"adaptive-floor"
        # Strong measured headroom takes priority over an optional network
        # recommendation. Larger jumps are not extrapolated NN forecasts.
        two=max(lo,w-2)
        if (headroom>=3.5 and self.reserve_debt>=6 and
                self.quiet>=max(6,dwell+3) and two>floor+.05 and risk<.30):
            return two,"reserve-release"
        if headroom>=2.0 and self.quiet>=dwell:
            return one,"headroom-release"
        # Neural value is a reversible earlier probe in the ambiguous band,
        # not a reason to block a clearly safe deterministic opportunity.
        if self.last_prediction and headroom>=1.3 and self.quiet>=max(5,dwell-1) and risk<.45:
            _,ps=self.last_prediction
            down=ps[0]
            paired=down.get("effect_min")
            if paired is not None:
                loss=max(0.,max(-paired[j] for j in (0,1,4,5)))
                lower=min(down["mean"][0]+self.hold_bias[0],
                          down["mean"][1]+self.hold_bias[1],down["mean"][3])
                # Shared model error remains possible; only one watt, with
                # native rollback and bounded failure memory.
                if loss<=.045 and lower>=.94 and max(self.action_error)<.13:
                    return one,"neural-release"
        # Never lock at a high TDP just because the model lacks confidence.
        # Volatility falls with sustained clean operation, so the deadline
        # is finite even after a burst of failed probes.
        if self.clean_count>=16+round(12*risk) and t-self.last_change>=16:
            return one,"periodic-release"
        return w,"volatility-hold"

    def applied(self,t,old,new,reason,obs):
        prior_floor=self.failed_floor
        prior_failures=self.failure_count
        super().applied(t,old,new,reason,obs)
        if abs(old-new)<.05:return
        self.quiet=0
        if new<old and reason.endswith("release"):
            self.probe_signature=self._signature(obs) if self._valid(obs) else None
        elif reason in ("probe-rollback","probe-timeout","probe-no-data"):
            self.volatility=max(self.volatility,.55 if reason=="probe-rollback" else .25)
            self.failure_pressure=min(1.,max(self.failure_pressure,.65)+.15)
            # A nonbinding stall or FG-only fault does not establish a power
            # floor. Still restore immediately and retain a bounded retry delay.
            binding_native=(self._valid(obs) and obs["real"]/obs["cap"]<.95 and obs["draw"]>=old-1.2)
            if reason=="probe-rollback" and not binding_native:
                self.failed_floor=prior_floor
                self.failure_count=prior_failures
                self.counts["ambiguous_rollback"]+=1
                self.block_until=max(self.block_until,t+10)
            elif reason=="probe-rollback" and self.failed_floor and self.probe_signature:
                failed,until,_=self.failed_floor
                # Reference the measured demand before the attempted descent,
                # not an artificially capped draw at the failed lower TDP.
                self.failed_floor=(failed,until,max(0.,new-self.probe_signature[2]))
            self.probe_signature=None
        elif new>old:
            self.volatility=max(self.volatility,.40)
            self.probe_signature=None
            if self.pending is not None and self._valid(obs) and reason in (
                    "binding-recovery","neural-recovery","bounded-fallback"):
                self.raise_signature=(t,self._signature(obs),new-old)
            else:self.raise_signature=None
