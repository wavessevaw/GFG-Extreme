"""Independent KNG controller research. Pure decisions, no hardware I/O.

Neural action effects rank hold / -1 / +1 / +2. Fresh measured evidence,
reversible probes and a bounded deficit budget constrain decisions. Safety
limits are imposed by the caller. This is NOT a production replacement.
"""
from collections import deque,Counter
from statistics import median
import math
from .neural_governor import features,finite,action_features
from .neural_mpc import score

class AdaptiveController:
    def __init__(self,ensemble,mode="battery"):
        self.ensemble=ensemble
        self.mode=mode
        self.ctx=None
        self.hist=deque(maxlen=12)
        self.rows=deque(maxlen=12)
        self.good={}
        self.probe=None
        self.last_change=-1e9
        self.block_until=-1e9
        self.bad_since=None
        self.clean_count=0
        self.hold_bias=[0.,0.]
        self.action_error=[.05,.05]
        self.pending=None
        self.last_prediction=None
        self.regime=0
        self.counts=Counter()
        self.last_t=None
        self.prev_tdp=None
        self.ineffective=0
        self.raise_cooldown=-1e9
        self.failed_floor=None
        self.failure_count=0
        self.reserve_debt=0.
        self.last_draw=None
        self.last_up=-1e9
        self.response_memory=deque(maxlen=6)
        self.last_prediction=None

    def reset(self,context,mode):
        model=self.ensemble
        self.__init__(model,mode)
        self.ctx=context

    def _valid(self,o):
        return all(finite(o.get(k)) for k in ("real","pace","cap","tdp","draw")) and o["cap"]>0 and o["real"]>=0 and 0<=o["pace"]<=1 and o["draw"]>=0

    def _predict(self,o,lo,hi):
        if len(self.hist)!=12 or not self.ensemble:
            return None
        if not all(r[11]>.5 for r in list(self.hist)[-3:]):
            return None
        tdp=o["tdp"]
        actions=[max(lo,min(hi,tdp+d)) for d in (-1,0,1,2)]
        try:
            pred=self.ensemble.predict(list(self.hist),[action_features(tdp,w,o["cap"],o["age"]) for w in actions])
            if not all(math.isfinite(v) for p in pred for v in p["mean"]+p["spread"]):
                return None
            return actions,pred
        except (ValueError,TypeError,ArithmeticError):
            return None

    def _calibrate(self,t,o):
        if not self.pending:return
        start,watts,expected,old,rows=self.pending
        if abs(watts-o["tdp"])>.05 or t-start!=len(rows)+1 or not self._valid(o):
            self.pending=None
            return
        rows.append((o["real"]/o["cap"],o["pace"]))
        if len(rows)<3:return
        new=[sum(r[j] for r in rows)/3 for j in range(2)]
        if expected is not None:
            for j in range(2):
                residual=new[j]-expected[j]
                self.hold_bias[j]=max(-.08,min(.08,.85*self.hold_bias[j]+.15*residual))
                self.action_error[j]=max(.015,min(.3,.85*self.action_error[j]+.15*abs(residual)))
            self.counts["adapted"]+=1
        if old is not None:
            # Observed response, not causal proof. Restrict its lifetime.
            improvement=new[0]-old[0]
            self.response_memory.append((t,watts,improvement,new[1]-old[1]))
            if improvement<.025 and new[0]<.95:
                self.ineffective=min(3,self.ineffective+1)
                self.raise_cooldown=t+min(12,4*self.ineffective)
                self.counts["ineffective_raise"]+=1
            else:
                self.ineffective=0
                self.raise_cooldown=-1e9
        self.pending=None

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
        self.last_prediction=None
        mode=context[3]
        if context!=self.ctx:
            self.reset(context,mode)
        w=o["tdp"]
        if not all(finite(v) for v in (w,lo,hi)) or lo>hi:
            return w,"invalid-limit"
        if self.last_t is not None and t!=self.last_t+1:
            self.rows.clear();self.hist.clear();self.pending=None;self.clean_count=0;self.bad_since=None
        self.last_t=t
        if self.prev_tdp is not None and abs(self.prev_tdp-w)>.05:
            # Uncommanded change invalidates all local inference.
            self.rows.clear();self.hist.clear();self.pending=None;self.probe=None;self.clean_count=0
            self.failed_floor=None;self.response_memory.clear();self.reserve_debt=0.
            self.ineffective=0;self.raise_cooldown=-1e9
        self.prev_tdp=w
        if w>hi+.05:return hi,"safety-limit"
        if hold_ceiling or mode=="quality":
            self.probe=None;self.pending=None
            return hi,"pilot-or-quality"
        if not self._valid(o):
            self.clean_count=0;self.pending=None;self.rows.clear()
            self.hist.clear();self.bad_since=None
            if self.probe is not None:
                return min(hi,self.probe[0]),"probe-no-data"
            return w,"missing-data"
        try:self.hist.append(features(**o))
        except ValueError:return w,"invalid-history"
        ratio=o["real"]/o["cap"];pace=o["pace"];draw=o["draw"]
        self._calibrate(t,o)
        row=(t,w,ratio,pace,draw)
        old=list(self.rows)[-6:]
        if len(old)>=5 and all(abs(x[1]-w)<.05 for x in old):
            drift=max(abs(ratio-median(x[2] for x in old[:3])),
                      abs(pace-median(x[3] for x in old[:3])),
                      abs(draw-median(x[4] for x in old[:3]))/8)
            if drift>.28:
                self.regime+=1;self.hold_bias=[v*.25 for v in self.hold_bias]
                self.action_error=[max(.06,v) for v in self.action_error]
                self.pending=None
                # A noisy transition alone is not evidence that a failed
                # lower point has become safe. Retain the floor until the
                # draw is demonstrably lower or its bounded lease expires.
        self.rows.append(row)
        self.reserve_debt=max(0.,min(40.,.94*self.reserve_debt+max(0.,w-draw-1.)))
        if self.failed_floor:
            failed,until,reference=self.failed_floor
            recent=list(self.rows)[-4:]
            lighter=(len(recent)==4 and all(abs(x[1]-w)<.05 and x[2]>=.985 and x[3]>=.985 for x in recent)
                     and max(x[4] for x in recent)<reference-1.3 and w-max(x[4] for x in recent)>=2.)
            if t>=until or lighter:
                self.failed_floor=None
                self.failure_count=0
                self.block_until=min(self.block_until,t)
                self.counts["floor_expired" if t>=until else "floor_revalidated"]+=1
        self.last_draw=draw
        clean=ratio>=.985 and pace>=.985
        self.clean_count=self.clean_count+1 if clean else 0
        bad=ratio<.95 or pace<.95
        native_bad=ratio<.95
        self.bad_since=(t if self.bad_since is None else self.bad_since) if bad else None
        if clean and self.clean_count>=4:
            self.good[round(w,1)]=t
        self.good={p:at for p,at in self.good.items() if t-at<=90}
        if self.probe is not None:
            previous,started,fail=self.probe
            fail=fail+1 if bad else 0
            self.probe=(previous,started,fail)
            if ratio<.85 or pace<.85 or fail>=2:
                return min(hi,previous),"probe-rollback"
            if t-started>=5 and self.clean_count>=3:
                self.probe=None
                self.counts["accepted"]+=1
            elif t-started>=8:
                return min(hi,previous),"probe-timeout"
            else:
                return w,"probe-monitor"
        pred=self._predict(o,lo,hi)
        self.last_prediction=pred
        if t-self.last_change<2:return w,"settle"
        if bad:
            elapsed=t-self.bad_since
            binding=draw>=w-1.2
            if w>=hi-.05:return w,"ceiling"
            # Native and generation deficits are separate. A pace-only
            # deficit may still be power-sensitive, but requires either
            # measured binding or a positive predicted pace response.
            neural_gain=None
            pace_gain=None
            if pred:
                _,ps=pred
                neural_gain=max(ps[3]["mean"][j]-ps[1]["mean"][j] for j in (0,4))
                pace_gain=max(ps[3]["mean"][j]-ps[1]["mean"][j] for j in (1,5))
            if binding and native_bad and (ratio<.85 or elapsed>=1):
                return min(hi,w+2 if ratio<.85 else w+1),"binding-recovery"
            if not native_bad and (pace_gain is None or pace_gain<.035) and not binding:
                return w,"pace-only-hold"
            # Await the complete response to the last non-emergency raise.
            # Do not let an elapsed deficit bypass the ineffective-response
            # cooldown on every tick, as in Phase 6.
            if self.pending is not None or t-self.last_up<4:
                return w,"response-settle"
            if t<self.raise_cooldown:
                return w,"no-response-hold"
            if elapsed<2:return w,"transient-hold"
            if pred:
                actions,ps=pred
                idx=min((1,2,3),key=lambda i:(score(ps[i],actions[i]-w),i))
                gain=neural_gain if native_bad else pace_gain
                if idx>1 and gain is not None and gain>=.035:
                    return min(hi,w+1),"neural-recovery"
            # A bounded one-watt diagnostic retry remains available for
            # CPU bottlenecks or uncertain telemetry. No blind +2 ratchet.
            if elapsed>=5 and t-self.last_up>=max(5,4*self.ineffective):
                if native_bad or binding:
                    return min(hi,w+1),"bounded-fallback"
            return w,"wait-for-response"
        if not clean or w<=lo+.05 or t<self.block_until:
            return w,"hold"
        # Native FPS at the cap is censored. Do not equate cap-held with
        # abundant headroom. A neural prediction can authorize an experiment,
        # not permanently certify a lower wattage.
        q=list(self.rows)[-3:]
        if len(q)<3 or self.clean_count<3 or not all(abs(r[1]-w)<.05 for r in q):
            return w,"clean-evidence"
        headroom=min(w-r[4] for r in q)
        target=max(lo,w-1)
        if self.failed_floor and target<=self.failed_floor[0]+.05:
            return w,"adaptive-floor"
        if pred:
            _,ps=pred
            hold,down=ps[1],ps[0]
            risk=max(hold["mean"][j]-down["mean"][j]+.5*down["spread"][j] for j in (0,1,4,5))
            min_forecast=min(down["mean"][0]+self.hold_bias[0],down["mean"][1]+self.hold_bias[1],down["mean"][3])
            if headroom>=1.5 and risk<.06 and min_forecast>=.90 and max(self.action_error)<.15:
                # The network was trained for -1 W, never extrapolate it
                # to a larger decrease. A separate high-headroom jump
                # below is a measured, reversible experiment.
                return target,"neural-release"
        # The model cannot permanently prevent exploration. A strong draw
        # reserve permits a one-watt probe; otherwise periodic bounded probe.
        if headroom>=3.2 and self.clean_count>=4 and self.reserve_debt>=6:
            jump=max(lo,w-2)
            if not self.failed_floor or jump>self.failed_floor[0]+.05:
                return jump,"reserve-release"
        if headroom>=2.0 and self.clean_count>=4:
            return target,"headroom-release"
        if self.clean_count>=16 and t-self.last_change>=16:
            return target,"periodic-release"
        return w,"hold"

    def applied(self,t,old,new,reason,obs):
        """Call only after an actuator verified a real change."""
        if abs(old-new)<.05:return
        self.counts[reason]+=1
        self.last_change=t;self.prev_tdp=new;self.clean_count=0
        self.rows.clear()
        if reason in ("probe-rollback","probe-timeout","probe-no-data"):
            self.probe=None
            self.block_until=t+8
            self.pending=None
            # Missing data or a timeout is not proof of insufficient power.
            if reason=="probe-rollback" and self._valid(obs):
                self.failure_count=min(4,self.failure_count+1)
                self.failed_floor=(old,t+min(90,18*2**(self.failure_count-1)),obs["draw"])
                self.counts["floor_recorded"]+=1
            return
        if new<old and reason.endswith("release"):
            self.probe=(old,t,0)
        elif new>old:
            self.probe=None
        else:self.probe=None
        pred=self.last_prediction
        expected=None
        if pred:
            actions,ps=pred
            idx=min(range(4),key=lambda i:abs(actions[i]-new))
            if abs(actions[idx]-new)<.05:expected=ps[idx]["mean"][:2]
        if new>old:self.last_up=t
        pre=(obs["real"]/obs["cap"],obs["pace"]) if self._valid(obs) and new>old and reason in ("binding-recovery","neural-recovery","bounded-fallback") else None
        self.pending=(t,new,expected,pre,[]) if expected is not None or pre is not None else None
