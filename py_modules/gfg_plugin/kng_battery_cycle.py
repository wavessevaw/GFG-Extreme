"""Continuous one-watt search for Battery and Autopilot. RC2 Hotfix3.

At cap 30, 27-30 native FPS is usable, 26 FPS is the lower guard.
Thresholds scale with the locked base point (including 60 Hz x2).
Neural inference may add at most two seconds to a measured descent;
it never owns the retry deadline. Legacy shell owns the actuator.
"""
from .kng_controller_adaptive_energy import AdaptiveEnergyController
from .neural_governor import features,finite

class BatteryCycle(AdaptiveEnergyController):
    target_ratio=.90
    floor_ratio=26/30
    pace_ratio=.87
    release_wait=(4,8,14)
    up_wait=4
    nonbinding_wait=6
    nonbinding_cooldown=12
    retry_fast=6
    retry_binding=(12,4,24)
    reason_prefix="battery"

    def healthy(self,r):
        return r[2]>=self.target_ratio and r[3]>=self.pace_ratio

    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.retry_at=-1e9
        self.rejects=0
        self.low_since=None
        self.last_good_draw=None

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
        if context!=self.ctx:self.reset(context)
        w=o["tdp"]
        if not all(finite(v) for v in (w,lo,hi)) or lo>hi:return w,"invalid-limit"
        if self.last_w is not None and abs(w-self.last_w)>.05:self.reset(context)
        gap=self.last_t is not None and t!=self.last_t+1
        self.last_t=t;self.last_w=w
        if w>hi+.05:self.tx=None;return hi,"safety-limit"
        if hold_ceiling or context[3]=="quality":self.tx=None;return hi,"pilot-or-quality"
        if gap or not self.valid(o):
            self.clean=self.quiet=0;self.rows.clear();self.hist.clear();self.low_since=None
            if self.tx and self.tx[0] in ("probe","undo"):
                return min(hi,self.tx[2]),"probe-no-data" if self.tx[0]=="probe" else "loan-undo-rollback"
            self.tx=None
            return w,"missing-data"
        state=self.state(o);_,draw,ratio,pace,_,_=state
        self.clean=self.clean+1 if self.healthy(state) else 0
        self.low_since=(t if self.low_since is None else self.low_since) if ratio<self.target_ratio else None
        self.rows.append(state)
        if self.ensemble:self.hist.append(features(**o))
        binding=draw>=w-1.2
        if self.tx:
            kind,start,old,new,pre,samples=self.tx
            if abs(w-new)>.05:self.tx=None
            elif kind=="probe":
                samples.append(state)
                # 27-28 FPS is healthy. A single 26-27 sample is tolerated;
                # a severe or persistent native deficit cancels this probe.
                severe=ratio<.80 or (ratio<self.floor_ratio and binding)
                persistent=len(samples)>=2 and all(r[2]<self.target_ratio for r in samples[-2:])
                pacing=(len(samples)>=2 and all(r[3]<max(.80,self.pace_ratio-.06,pre[3]-.10) for r in samples[-2:]))
                if severe or persistent or pacing:
                    return min(hi,old),"probe-rollback"
                if len(samples)>=5 and self.healthy(state) and sum(self.healthy(r) for r in samples[-5:])>=4:
                    self.tx=None;self.counts["accepted"]+=1
                    self.rejects=0
                    self.last_good_draw=max(r[1] for r in samples[-5:])
                elif len(samples)>=9:
                    return min(hi,old),"probe-timeout"
                else:return w,"probe-monitor"
            elif kind=="raise":
                samples.append(state)
                if len(samples)<4:return w,"response-settle"
                self.tx=None
                # A nonbinding raise which did not improve native FPS is
                # not a reason to ratchet to the ceiling.
                gain=sum(r[2] for r in samples)/len(samples)-pre[2]
                if (gain<.025 and ratio<self.target_ratio and max(r[1] for r in samples)<=old-1.1
                        and max(r[2] for r in samples)-min(r[2] for r in samples)<=.08
                        and old>=lo):
                    return old,"ineffective-loan-release"
            elif kind=="undo":
                samples.append(state)
                if ratio<pre[2]-.035 or (ratio<self.floor_ratio and binding):
                    return min(hi,old),"loan-undo-rollback"
                if len(samples)>=3:
                    self.tx=None;self.retry_at=t+8
                    self.counts["loan_return_accepted"]+=1
                else:return w,"loan-undo-monitor"
        if t-self.last_write<2:return w,"settle"
        rows=list(self.rows)
        if ratio<self.target_ratio:
            if w>=hi-.05:return w,"ceiling"
            recent=rows[-4:]
            sustained=len(recent)>=3 and sum(r[2]<self.target_ratio for r in recent)>=3
            hard=len(recent)>=2 and all(r[2]<self.floor_ratio for r in recent[-2:])
            # Always one watt; ordinary isolated dips never raise power.
            # Nonbinding deficits get a longer confirmation interval.
            elapsed=t-self.low_since if self.low_since is not None else 0
            if t-self.last_raise>=self.up_wait and binding and (hard or sustained):
                return min(hi,w+1),"binding-recovery"
            if t-self.last_raise>=self.nonbinding_cooldown and t>=self.retry_at and elapsed>=self.nonbinding_wait and sustained:
                return min(hi,w+1),"bounded-fallback"
            return w,"deficit-confirm"
        if not self.healthy(state) or w<=lo+.05 or t<self.retry_at:
            return w,"hold"
        q=rows[-4:]
        if len(q)<4 or sum(self.healthy(r) for r in q)<3 or any(r[2]<self.floor_ratio or r[3]<.80 for r in q):
            return w,"clean-evidence"
        headroom=w-max(r[1] for r in q)
        # Rapid search when clearly spare; otherwise keep periodic one-watt
        # exploration alive even with no measured spare or no CPU/GPU data.
        wait=self.release_wait[0] if headroom>=2.0 else self.release_wait[1] if headroom>=1.0 else self.release_wait[2]
        if t-self.last_write<wait:return w,"cycle-dwell"
        target=max(lo,w-1)
        # The risk model was trained at x2/x3. At x3.75 (or a
        # lower cap outside that training range) use the measured cycle.
        # Do not silently drop out of KNG or extrapolate the network.
        p=self.predict(o,target) if self.ensemble and len(self.hist)==12 and 2<=o["mult"]<=3 else None
        if p and p["max"][5]>.65 and p["mean"][1]>.10 and t-self.last_write<wait+2:
            self.counts["risk_veto"]+=1
            return w,"risk-defer"
        return target,self.reason_prefix+"-cycle-release"

    def applied(self,t,old,new,reason,o):
        if abs(new-old)<.05:return
        prior=self.tx
        self.counts[reason]+=1
        self.last_write=t;self.last_w=new
        self.rows.clear();self.clean=self.quiet=0;self.low_since=None
        self.tx=None
        if new>old:self.last_raise=t
        if reason in ("probe-rollback","probe-timeout","probe-no-data"):
            # Never permanent floors. A genuinely power-limited retry may
            # cool down longer; a one-off nonbinding hitch only six seconds.
            binding=self.valid(o) and o["draw"]>=old-1.2 and o["real"]/o["cap"]<self.target_ratio
            self.rejects=min(3,self.rejects+1) if binding else 0
            base,step,limit=self.retry_binding
            self.retry_at=t+(min(limit,base+step*self.rejects) if binding else self.retry_fast)
            return
        if reason=="loan-undo-rollback":
            self.retry_at=t+12;return
        if not self.valid(o):return
        pre=self.state(o)
        if reason=="ineffective-loan-release":
            self.tx=("undo",t,old,new,pre,[])
            self.retry_at=t+8
        elif new<old and reason.endswith("release"):
            self.tx=("probe",t,old,new,pre,[])
        elif new>old and reason=="bounded-fallback":
            self.tx=("raise",t,old,new,pre,[])
        elif new>old:
            self.retry_at=t+4

class AutopilotCycle(BatteryCycle):
    """Same continuous power search, but retain the pilot's 93% target
    at each locked base point. The pilot alone changes the FPS cap."""
    target_ratio=.93
    floor_ratio=.88
    pace_ratio=.93
    release_wait=(4,7,12)
    up_wait=4
    nonbinding_wait=7
    nonbinding_cooldown=14
    retry_fast=6
    retry_binding=(12,4,24)
    reason_prefix="autopilot"
