"""KNG Phase 10: trust region for reversible power descent.

Estimate a local response envelope from observed, verified probes. Capped
FPS is censored: zero observed loss is not proof of zero sensitivity.
Draw settling is a proxy, not a measurement of actuator latency.
No hardware I/O; no changes to Phase 9 recovery or power-loan transactions.
"""
from collections import deque
from statistics import median
from .kng_controller_reserve import ReserveResponseController

class TrustRegionController(ReserveResponseController):
    quantum=1.
    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.samples=deque(maxlen=8)
        self.trial=None
        self.last_reject=-1e9
        self.last_recovery=-1e9
        self.settle_hint=3.
        self.region=.0
        self.last_seen_w=None
        self.last_seen_t=None

    def _record(self,t,w,o,accepted):
        tr=self.trial
        self.trial=None
        if not tr:return
        start,old,new,pre,rows=tr
        if not rows:return
        # Treat measured loss as a conservative local indicator. Never
        # infer the true minimum wattage or causality from a single probe.
        drop=max(0.,pre[0]-min(r[0] for r in rows),
                    pre[1]-min(r[1] for r in rows))
        delta=max(.45,old-new)
        latency=1
        for i in range(1,len(rows)):
            if abs(rows[i][2]-rows[i-1][2])>.25:
                latency=i+1
        self.samples.append((t,new,pre[2],delta,drop/delta,accepted,latency))
        self.settle_hint=max(2.,min(7.,.7*self.settle_hint+.3*latency))
        self.counts["trust_observed"]+=1

    def _local(self,t,w,draw):
        return [r for r in self.samples if t-r[0]<=90 and abs(r[1]-w)<=3.1
                and abs(r[2]-draw)<=1.8]

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
        if context!=self.ctx:
            self.reset(context,context[3])
        w=o["tdp"]
        valid=self._valid(o)
        # Clear local evidence on external or discontinuous changes, not on
        # our own verified writes (applied updates last_seen_w).
        if ((self.last_seen_w is not None and abs(w-self.last_seen_w)>.05) or
                (self.last_seen_t is not None and t!=self.last_seen_t+1)):
            self.trial=None;self.samples.clear();self.settle_hint=3.
            self.last_reject=t
        self.last_seen_w=w;self.last_seen_t=t
        if self.trial is not None:
            start,old,new,pre,rows=self.trial
            if (not valid or abs(w-new)>.05 or t-start!=len(rows)+1 or
                    hold_ceiling or context[3]=="quality"):
                self.trial=None
            else:
                rows.append((o["real"]/o["cap"],o["pace"],o["draw"]))
        probing=self.probe is not None
        target,reason=super().decide(t,context,o,lo,hi,hold_ceiling)
        if probing and self.trial is not None:
            if reason=="probe-rollback":
                self._record(t,w,o,False)
            elif reason in ("probe-timeout","probe-no-data","safety-limit","pilot-or-quality"):
                self.trial=None
            elif self.probe is None:
                self._record(t,w,o,True)
        # No interference with any upward action, pending probe, pilot,
        # thermal protection, or the independent ineffective-loan return.
        if (not valid or target>=w-.05 or not reason.endswith("release")
                or reason=="ineffective-loan-release" or self.probe is not None
                or self.undo is not None or hold_ceiling or context[3]=="quality"):
            return target,reason
        q=list(self.rows)[-4:]
        if len(q)<3:return w,"trust-evidence"
        draw=max(r[4] for r in q)
        risk=max(self.volatility,self.failure_pressure,self.telemetry_debt)
        local=self._local(t,w,draw)
        bad=[r for r in local if not r[5]]
        good=[r for r in local if r[5]]
        # Slower response or recent bad probes contracts the trust region.
        # The contraction decays with time and independent clean evidence.
        recent_reject=t-self.last_reject<20
        recent_raise=t-self.last_recovery<12
        slope=max((r[4] for r in local),default=.04)
        bound=2.
        if (risk>=.35 or recent_reject or recent_raise or bad or
                self.quiet<max(6,round(self.settle_hint)+2)):
            bound=1.
        elif not good and self.quiet<8:
            bound=1.
        # On strongly volatile scenes, retain the Phase 8 quiet interval for
        # ordinary full-watt releases. A half-watt arm tests smaller probes.
        if risk>.60 and self.quiet<4+round(8*risk):
            if self.quantum<1 and self.quiet>=5 and w-draw>=2.0:
                bound=.5
            else:
                return w,"trust-volatile-hold"
        if slope>.035 or (recent_reject and risk>.45):
            bound=min(bound,self.quantum)
        if t-self.last_change<max(2,round(self.settle_hint)):
            return w,"trust-settle"
        # Quantize DOWN the size of the move; do not jump across an
        # empirical floor or measured reserve. Periodic discovery remains
        # allowed even when draw follows the cap, as in Phase 9.
        max_step=min(w-target,bound)
        if reason!="periodic-release":
            measured=max(lo,draw+self.reserve_w)
            if reason=="neural-reserve-release":
                measured=max(lo,measured-.35)
            max_step=min(max_step,max(0.,w-measured+.01))
        if self.failed_floor:
            max_step=min(max_step,max(0.,w-self.failed_floor[0]-.10))
        steps=int((max_step+1e-6)/self.quantum)
        self.region=steps*self.quantum
        if steps<1:return w,"trust-floor-hold"
        result=max(lo,w-self.region)
        if result>=w-.05:return w,"trust-hold"
        return result,"trust-periodic-release" if reason=="periodic-release" else "trust-release"

    def applied(self,t,old,new,reason,obs):
        super().applied(t,old,new,reason,obs)
        if abs(old-new)<.05:return
        self.last_seen_w=new
        if new>old:
            self.last_recovery=t
        if reason in ("probe-rollback","probe-timeout","probe-no-data","loan-undo-rollback"):
            self.last_reject=t
            self.trial=None
        elif new<old and reason.startswith("trust-") and reason.endswith("release") and self._valid(obs):
            self.trial=(t,old,new,(obs["real"]/obs["cap"],obs["pace"],obs["draw"]),[])
        else:
            self.trial=None

class FractionalTrustController(TrustRegionController):
    quantum=.5
