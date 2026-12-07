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

class NeuralController:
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
            if max(new[0]-old[0],new[1]-old[1])<.025 and min(new)<.95:
                self.ineffective+=1
                self.raise_cooldown=t+min(4,2*self.ineffective)
            else:
                self.ineffective=0
        self.pending=None

    def decide(self,t,context,o,lo=4.,hi=15.,hold_ceiling=False):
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
        self.prev_tdp=w
        if w>hi+.05:return hi,"safety-limit"
        if hold_ceiling or mode=="quality":
            self.probe=None;self.pending=None
            return hi,"pilot-or-quality"
        if not self._valid(o):
            self.clean_count=0;self.pending=None;self.rows.clear()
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
                self.pending=None;self.ineffective=0;self.raise_cooldown=-1e9
        self.rows.append(row)
        clean=ratio>=.985 and pace>=.985
        self.clean_count=self.clean_count+1 if clean else 0
        bad=ratio<.95 or pace<.95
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
            # A bounded waiting budget: immediate severe binding recovery,
            # short uncertainty budget for suspected stalls; never indefinite.
            if w>=hi-.05:return w,"ceiling"
            neural_gain=None
            if pred:
                _,ps=pred
                neural_gain=max(ps[3]["mean"][j]-ps[1]["mean"][j] for j in (0,1,4,5))
            if binding and (min(ratio,pace)<.85 or elapsed>=1):
                return min(hi,w+2 if min(ratio,pace)<.85 else w+1),"binding-recovery"
            if t<self.raise_cooldown and elapsed<5:return w,"no-response-hold"
            if elapsed<2 and (neural_gain is None or neural_gain<.035):
                return w,"transient-hold"
            if pred:
                actions,ps=pred
                idx=min((1,2,3),key=lambda i:(score(ps[i],actions[i]-w),i))
                if idx>1 and neural_gain is not None and neural_gain>=.025:
                    return actions[idx],"neural-recovery"
            if elapsed>=5:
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
        if pred:
            _,ps=pred
            hold,down=ps[1],ps[0]
            risk=max(hold["mean"][j]-down["mean"][j]+.5*down["spread"][j] for j in (0,1,4,5))
            min_forecast=min(down["mean"][0]+self.hold_bias[0],down["mean"][1]+self.hold_bias[1],down["mean"][3])
            if headroom>=1.5 and risk<.06 and min_forecast>=.90 and max(self.action_error)<.15:
                return target,"neural-release"
        # The model cannot permanently prevent exploration. A strong draw
        # reserve permits a one-watt probe; otherwise periodic bounded probe.
        if headroom>=2.0 and self.clean_count>=4:
            return target,"headroom-release"
        if self.clean_count>=12 and t-self.last_change>=12:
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
            self.block_until=t+12
            self.pending=None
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
        pre=(obs["real"]/obs["cap"],obs["pace"]) if self._valid(obs) and new>old and "recovery" in reason else None
        self.pending=(t,new,expected,pre,[]) if expected is not None or pre is not None else None
