"""KNG Phase 13: standalone compact candidate. No production I/O.

One verified transaction at a time: probe, optional raise, or loan return.
Integer watts only. All timing is in consecutive one-second observations.
Observed response is not a causal estimate. Controller does not own hardware.
"""
from collections import Counter,deque
from statistics import median
from .neural_governor import features,finite

# Match Battery/Autopilot's production cadence contract. A normal
# 93-98% PACE sample is not a permanent ban on searching for lower TDP.
GOOD_FPS=.95
GOOD_PACE=.93
BAD_FPS=.93
BAD_PACE=.93

def good(r):
    return r[2]>=GOOD_FPS and r[3]>=GOOD_PACE

def bad_row(r):
    return r[2]<BAD_FPS or r[3]<BAD_PACE

class AdaptiveEnergyController:
    # Each factor is tested independently and in every combination.
    dynamic_descent=False
    dynamic_wait=False
    dynamic_recovery=False
    dynamic_context=False
    deficit_release=False
    fast_descent=False
    wait_guard=False
    release_recovery=False
    persistent_context=False
    def __init__(self,ensemble,mode="battery"):
        self.ensemble=ensemble
        self.ctx=None
        self.counts=Counter()
        self.hist=deque(maxlen=12)
        self.rows=deque(maxlen=8)
        self.failures=deque(maxlen=8)
        self.response=deque(maxlen=6)
        self.tx=None
        self.last_t=None
        self.last_w=None
        self.last_write=-1e9
        self.last_raise=-1e9
        self.block=-1e9
        self.bad_since=None
        self.clean=0
        self.quiet=0
        self.risk=0.
        self.veto=None
        self.failure_history=deque(maxlen=12)
        self.recovery=None
        self.last_deficit=-1e9
        self.last_rollback=-1e9
        self.verified=deque(maxlen=8)
        self.deficit_retry=-1e9
        self.deficit_reference=None
        self.debt_anchor=None
        self.debt_deadline=-1e9

    def reset(self,context):
        model=self.ensemble
        counts=self.counts
        self.__init__(model,context[3])
        self.ctx=context
        self.counts=counts

    @staticmethod
    def valid(o):
        return all(finite(o.get(k)) for k in ("tdp","cap","real","pace","draw")) and o["cap"]>0 and o["real"]>=0 and 0<=o["pace"]<=1 and o["draw"]>=0

    @staticmethod
    def state(o):
        return (o["tdp"],o["draw"],o["real"]/o["cap"],o["pace"],
                o["cpu"] if finite(o.get("cpu")) else None,
                o["gpu"] if finite(o.get("gpu")) else None)

    @staticmethod
    def similar(a,b):
        if abs(a[0]-b[0])>.55 or abs(a[1]-b[1])>1.0 or abs(a[2]-b[2])>.07 or abs(a[3]-b[3])>.08:return False
        return all(x is not None and y is not None and abs(x-y)<=20 for x,y in zip(a[4:],b[4:]))

    def remember_failure(self,t,target,state,ambiguous):
        prior=[v for v in self.failures if abs(v[1]-target)<.1 and self.similar(v[2],state)]
        n=min(4,1+max((v[3] for v in prior),default=0))
        if self.persistent_context:
            # Keep recent matched failures beyond the active lease, but
            # never prevent re-evaluation in an observably different state.
            self.failure_history=deque((v for v in self.failure_history if t-v[0]<180),maxlen=12)
            similar=[v for v in self.failure_history if abs(v[1]-target)<.1 and self.similar(v[2],state)]
            n=min(4,1+max((v[3] for v in similar),default=0))
            self.failure_history.append((t,target,state,n))
        self.failures=deque((v for v in self.failures if v not in prior),maxlen=8)
        if self.dynamic_context:
            self.failure_history=deque((v for v in self.failure_history if t-v[0]<180),maxlen=12)
            similar=[v for v in self.failure_history if abs(v[1]-target)<.1 and self.similar(v[2],state)]
            n=min(4,1+max((v[3] for v in similar),default=0))
            self.failure_history.append((t,target,state,n))
            duration=min(90,(10 if ambiguous else 18)*n)
        else:
            duration=min(100,(12 if ambiguous else 22)*2**(n-1))
        self.failures.append((t+duration,target,state,n))
        self.counts["context_failure_recorded"]+=1

    def blocked(self,t,target,state):
        self.failures=deque((v for v in self.failures if v[0]>t),maxlen=8)
        for v in self.failures:
            if target>v[1]+.05 or not self.similar(state,v[2]):continue
            if self.dynamic_context:
                q=list(self.rows)[-4:]
                if (len(q)==4 and all(abs(r[0]-state[0])<.05 and good(r) for r in q)
                    and max(r[1] for r in q)<=v[2][1]-.65
                    and all(r[4] is not None and r[5] is not None for r in q)
                    and v[2][4] is not None and v[2][5] is not None
                    and max(r[4] for r in q)<=v[2][4]+5
                    and max(r[5] for r in q)<=v[2][5]+5):
                    self.counts["context_rehabilitation"]+=1
                    continue
            return True
        return False

    def predict(self,o,target):
        if not self.ensemble or len(self.hist)!=12 or not all(r[9]>.5 and r[11]>.5 for r in list(self.hist)[-3:]):
            return None
        self.counts["inference_calls"]+=1
        self.counts["model_evaluations"]+=len(self.ensemble.models)
        try:
            p=self.ensemble.predict(list(self.hist),o["tdp"],target,o["cap"],o["age"])
            return p if all(finite(v) for row in p.values() for v in row) else None
        except (ValueError,TypeError,ArithmeticError):
            return None

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
        if context!=self.ctx:self.reset(context)
        w=o["tdp"]
        if not all(finite(v) for v in (w,lo,hi)) or lo>hi:return w,"invalid-limit"
        if self.last_w is not None and abs(w-self.last_w)>.05:
            self.reset(context)
        gap=self.last_t is not None and t!=self.last_t+1
        self.last_t=t;self.last_w=w
        if w>hi+.05:
            self.tx=None;return hi,"safety-limit"
        if hold_ceiling or context[3]=="quality":
            self.tx=None;return hi,"pilot-or-quality"
        if gap or not self.valid(o):
            self.clean=self.quiet=0;self.hist.clear();self.rows.clear();self.bad_since=None
            self.risk=max(.45,self.risk)
            if self.tx and self.tx[0] in ("probe","undo","deficit"):
                return min(hi,self.tx[2]),("probe-no-data" if self.tx[0]=="probe" else
                    "deficit-rollback" if self.tx[0]=="deficit" else "loan-undo-rollback")
            self.tx=None
            return w,"missing-data"
        state=self.state(o);_,draw,ratio,pace,_,_=state
        clean=good(state)
        bad=bad_row(state)
        self.risk*=.91
        if self.rows and abs(self.rows[-1][0]-w)<.05 and t-self.last_write>=2:
            p=self.rows[-1]
            self.risk=min(1.,max(self.risk,abs(draw-p[1])/3,abs(ratio-p[2])*1.5,abs(pace-p[3])))
            self.quiet=self.quiet+1 if clean and good(p) and abs(draw-p[1])<=.65 else int(clean)
        else:self.quiet=int(clean)
        self.clean=self.clean+1 if clean else 0
        if bad:self.last_deficit=t
        if not bad:self.bad_since=None
        elif self.bad_since is None:self.bad_since=t
        self.rows.append(state)
        if self.ensemble:self.hist.append(features(**o))
        binding=draw>=w-1.2
        if self.tx:
            kind,start,old,new,pre,samples=self.tx
            if abs(w-new)>.05:
                self.tx=None
            elif kind=="probe":
                samples.append(state)
                if ratio<.85 or pace<.85 or (len(samples)>=2 and all(bad_row(r) for r in samples[-2:])):
                    return min(hi,old),"probe-rollback"
                if len(samples)>=5 and good(state) and sum(good(r) for r in samples[-5:])>=4:
                    self.tx=None;self.counts["accepted"]+=1
                    self.verified.append((t,new,pre,max(r[1] for r in samples)))
                elif len(samples)>=10:return min(hi,old),"probe-timeout"
                else:return w,"probe-monitor"
            elif kind=="deficit":
                # Validate relative to degraded baseline rather than cap.
                samples.append(state)
                if (ratio<pre[2]-.035 or pace<pre[3]-.035 or
                    draw>=w-1.0 or not finite(o.get("temp"))):
                    return min(hi,old),"deficit-rollback"
                if len(samples)>=5:
                    self.tx=None;self.counts["deficit_accepted"]+=1
                    self.deficit_retry=t+12
                    return w,"deficit-accepted"
                return w,"deficit-monitor"
            elif kind=="undo":
                if ratio<pre[2]-.035 or pace<pre[3]-.035 or (ratio<.95 and draw>=w-1.0):
                    return min(hi,old),"loan-undo-rollback"
                samples.append(state)
                if len(samples)>=3:
                    self.tx=None;self.counts["loan_return_accepted"]+=1
                    return w,"loan-return-accepted"
                return w,"loan-undo-monitor"
            elif kind=="raise":
                samples.append(state)
                # Binding recovery is never delayed by an optional raise.
                if binding and ratio<.95:
                    self.tx=None
                elif len(samples)>=3:
                    self.tx=None
                    meanratio=sum(r[2] for r in samples)/len(samples)
                    meanpace=sum(r[3] for r in samples)/len(samples)
                    no_gain=meanratio-pre[2]<.02 and meanpace-pre[3]<.02
                    stable=(max(r[2] for r in samples)-min(r[2] for r in samples)<=.08 and
                            max(r[3] for r in samples)-min(r[3] for r in samples)<=.08 and
                            max(r[1] for r in samples)-min(r[1] for r in samples)<=.75)
                    sensors=all(r[4] is not None and r[5] is not None for r in [pre]+samples)
                    sensors=sensors and all(abs(median(r[j] for r in samples)-pre[j])<=20 for j in (4,5))
                    if no_gain and stable and sensors and ratio<.95:
                        self.response.append((t+24,pre))
                        if max(r[1] for r in samples)<=old-1.2 and new-old<=1.05 and old>=lo and finite(o.get("temp")) and o["temp"]<78:
                            return old,"ineffective-loan-release"
                else:return w,"response-settle"
        if t-self.last_write<2:return w,"settle"
        # Recover power spent on an earlier binding demand once a genuine
        # light state is observed. No return while a transaction is active.
        # Ordinary probe semantics cover the downward action and rollback.
        if self.release_recovery and self.recovery and self.tx is None:
            start,old,new=self.recovery
            if abs(w-new)>.05 or t-start>20:
                self.recovery=None
            elif (t-start>=3 and clean and self.clean>=3 and len(self.rows)>=3
                  and all(abs(r[0]-w)<.05 and good(r) for r in list(self.rows)[-3:])
                  and w-max(r[1] for r in list(self.rows)[-3:])>=2.6
                  and w-1>=lo and t>=self.block and self.risk<.55
                  and not self.blocked(t,w-1,state)):
                return w-1,"binding-loan-release"
        if self.dynamic_recovery and self.debt_anchor is not None:
            if t>self.debt_deadline or w<=self.debt_anchor+.05:
                self.debt_anchor=None
            elif (clean and self.clean>=4 and t>=self.block and self.tx is None and
                  self.quiet>=4 and self.risk<.45 and t-self.last_deficit>=4):
                q=list(self.rows)[-4:]
                if (len(q)==4 and all(abs(r[0]-w)<.05 and good(r) for r in q)
                    and w-max(r[1] for r in q)>=2.25+.75*self.risk and
                    w-1>=max(lo,self.debt_anchor) and not self.blocked(t,w-1,state)):
                    return w-1,"debt-release"
        if bad:
            elapsed=t-self.bad_since
            self.veto=None
            if w<hi-.05 and binding and ratio<BAD_FPS and (ratio<.85 or elapsed>=1):
                return min(hi,w+(2 if ratio<.85 else 1)),"binding-recovery"
            # Optional reduction under persistent nonbinding deficit.
            # No reduction on a lone low-utilization observation.
            if (self.deficit_release and elapsed>=8 and t>=self.deficit_retry and
                t-self.last_write>=5 and w-1>=lo and not binding and
                finite(o.get("temp")) and o["temp"]<78 and self.tx is None):
                q=list(self.rows)[-6:]
                if (len(q)==6 and all(abs(r[0]-w)<.05 and r[1]<=w-2.6 and
                        r[4] is not None and r[5] is not None for r in q)
                        and max(r[2] for r in q)-min(r[2] for r in q)<=.045
                        and max(r[3] for r in q)-min(r[3] for r in q)<=.045
                        and max(r[1] for r in q)-min(r[1] for r in q)<=.6):
                    no_gain=any(v[0]>t and abs(state[0]-v[1][0])<=1.05 and
                            abs(state[1]-v[1][1])<=1.0 and abs(state[2]-v[1][2])<=.06 and
                            abs(state[3]-v[1][3])<=.06 for v in self.response)
                    fg_only=all(r[2]>=.985 and r[3]<.93 for r in q)
                    if no_gain or fg_only:
                        self.deficit_reference=(w,max(r[1] for r in q),min(r[2] for r in q),
                                                min(r[3] for r in q),state[4],state[5])
                        return w-1,"deficit-release"
            if w>=hi-.05:return w,"ceiling"
            if ratio>=BAD_FPS:return w,"pace-only-hold"
            self.response=deque((v for v in self.response if v[0]>t),maxlen=6)
            no_response=any(self.similar(state,r[1]) for r in self.response)
            retry=5
            if (self.wait_guard or self.dynamic_wait) and not binding:
                recent=list(self.rows)[-4:]
                stable_wait=(len(recent)==4 and all(abs(r[0]-w)<.05 and r[2]<.95 and r[1]<=w-1.8 for r in recent)
                    and max(r[1] for r in recent)-min(r[1] for r in recent)<=.70
                    and max(r[2] for r in recent)-min(r[2] for r in recent)<=.08
                    and all(r[4] is not None and r[5] is not None for r in recent))
                if stable_wait:
                    retry=12
                    if self.dynamic_wait:
                        matching=any(v[0]>t and abs(state[0]-v[1][0])<=1.05 and
                            abs(state[1]-v[1][1])<=.75 and abs(state[2]-v[1][2])<=.06 and
                            abs(state[3]-v[1][3])<=.06 for v in self.response)
                        retry=18 if matching else 8
                    # Positive neural evidence can shorten the wait, but
                    # cannot override binding recovery or extend indefinitely.
                    p=self.predict(o,min(hi,w+1)) if self.ensemble else None
                    if p and p["max"][1]<-.10 and p["max"][0]<-.05:retry=5
                    elif elapsed>=5:self.counts["nonbinding_defer"]+=1
            if self.dynamic_wait and no_response:
                no_response=no_response and t-self.last_raise<24
            if elapsed>=retry and t-self.last_raise>=retry and not no_response:
                return min(hi,w+1),"bounded-fallback"
            return w,"nonbinding-hold"
        if not clean or w<=lo+.05 or t<self.block:
            return w,"hold"
        q=list(self.rows)[-4:]
        # Allow one ordinary missed cadence sample per four observations,
        # but never proceed during a present deficit or a severe transient.
        if (len(q)<4 or not all(abs(r[0]-w)<.05 for r in q)
                or sum(good(r) for r in q)<3
                or any(r[2]<.85 or r[3]<.85 for r in q)):
            return w,"clean-evidence"
        if self.blocked(t,max(lo,w-1),state):
            self.counts["context_retry_avoided"]+=1
            return w,"context-failure-hold"
        headroom=w-max(r[1] for r in q)
        target=max(lo,w-1)
        # One-watt probe, with risk-sensitive dwell. Large reserve can
        # shorten the dwell, not increase step size near an unknown floor.
        dwell=4+round(7*self.risk)
        measured=headroom>=1.8+.65*self.risk and self.quiet>=dwell
        if self.fast_descent:
            measured=headroom>=1.5+.65*self.risk and self.quiet>=dwell
            if (measured and headroom>=4.0 and self.quiet>=6 and self.risk<.22
                    and t-self.last_deficit>=10 and t-self.last_raise>=10 and w-2>=lo
                    and not self.blocked(t,w-2,state)):
                target=w-2
        periodic=self.clean>=18+round(8*self.risk) and t-self.last_write>=18
        # A healthy but slightly uneven game must not stay at the ceiling
        # solely because the consecutive-clean counter keeps restarting.
        # This is a one-watt transaction, not a floor inferred from draw.
        tail=list(self.rows)[-8:]
        retry=(len(tail)==8 and sum(good(r) for r in tail)>=6
               and all(abs(r[0]-w)<.05 and r[2]>=.85 and r[3]>=.85 for r in tail)
               and headroom>=2.0 and t-self.last_write>=12 and t-self.last_rollback>=12)
        periodic=periodic or retry
        if self.dynamic_descent:
            matched=[v for v in self.verified if t-v[0]<=90 and abs(v[1]-w)<=2.1
                     and abs(v[3]-max(r[1] for r in q))<=1.0]
            if t-self.last_rollback>=18 and self.risk<.35:
                measured=measured or (headroom>=1.55+.6*self.risk and self.quiet>=5 and bool(matched))
                if (measured and headroom>=3.8 and self.quiet>=7 and self.risk<.18
                    and t-self.last_deficit>=12 and t-self.last_raise>=12 and len(matched)>=2
                    and w-2>=lo and not self.blocked(t,w-2,state)):
                    target=w-2
            if matched and t-self.last_rollback>=20 and self.risk<.25:
                periodic=periodic or (self.quiet>=12 and t-self.last_write>=12 and
                      max(r[1] for r in q)<=max(v[3] for v in matched)-.6)
        neural_candidate=(self.ensemble and self.quiet>=5 and self.risk<.45 and headroom>=1.4 and t-self.last_write>=5)
        if not (measured or periodic or neural_candidate):return w,"hold"
        p=self.predict(o,target) if self.ensemble else None
        if measured or periodic:
            if p and p["max"][5]>.65 and p["mean"][1]>.10:
                if self.veto is None:self.veto=t
                if t-self.veto<4:
                    self.counts["risk_veto"]+=1
                    return w,"risk-defer"
            return target,"compact-release"
        if p:
            threshold=self.ensemble.cal.get("threshold")
            if threshold is not None and p["max"][5]<=threshold and p["max"][1]<=.05 and p["mean"][4]>=.012:
                return target,"risk-model-release"
        return w,"hold"

    def applied(self,t,old,new,reason,o):
        if abs(new-old)<.05:return
        prior=self.tx
        self.counts[reason]+=1
        self.last_write=t;self.last_w=new
        self.rows.clear();self.clean=self.quiet=0;self.veto=None
        self.tx=None
        self.recovery=None
        if reason in ("safety-limit","pilot-or-quality"):
            self.debt_anchor=None
        if reason in ("probe-rollback","probe-timeout","probe-no-data","deficit-rollback","loan-undo-rollback"):
            self.last_rollback=t
        if new>old:
            self.last_raise=t
            if reason=="binding-recovery" and self.release_recovery:
                self.recovery=(t,old,new)
            if reason=="binding-recovery" and self.dynamic_recovery:
                self.debt_anchor=old if self.debt_anchor is None else min(old,self.debt_anchor)
                self.debt_deadline=t+30
        if reason in ("probe-rollback","probe-timeout","probe-no-data"):
            self.block=t+8
            self.risk=max(.55,self.risk)
            if reason=="probe-rollback" and prior and self.valid(o):
                # "old" is the rejected (lower) actual TDP in this call,
                # not the original higher TDP. Use the transaction explicitly.
                failed=prior[3]
                ambiguous=o["draw"]<failed-1.2 or o["real"]/o["cap"]>=BAD_FPS
                if ambiguous:
                    # An unrelated hitch is not a durable power floor.
                    self.failures.append((t+12,failed,prior[4],1))
                else:
                    self.remember_failure(t,failed,prior[4],False)
            return
        if reason=="loan-undo-rollback":
            self.block=t+8;self.risk=max(.55,self.risk)
            return
        if reason=="deficit-rollback":
            self.deficit_retry=t+35
            self.block=t+8;self.risk=max(.55,self.risk)
            return
        if not self.valid(o):return
        pre=self.state(o)
        if reason=="deficit-release":
            self.tx=("deficit",t,old,new,self.deficit_reference or pre,[])
            self.deficit_retry=t+12
        elif reason=="ineffective-loan-release":
            self.tx=("undo",t,old,new,pre,[])
        elif new<old and reason.endswith("release"):
            self.tx=("probe",t,old,new,pre,[])
        elif new>old and reason=="bounded-fallback":
            self.tx=("raise",t,old,new,pre,[])

def adaptive_arm(flags):
    if not 0<=flags<32:raise ValueError("flags")
    return type("AdaptiveEnergyArm%02d"%flags,(AdaptiveEnergyController,),dict(
        dynamic_descent=bool(flags&1),dynamic_wait=bool(flags&2),
        dynamic_recovery=bool(flags&4),dynamic_context=bool(flags&8),deficit_release=bool(flags&16)))
