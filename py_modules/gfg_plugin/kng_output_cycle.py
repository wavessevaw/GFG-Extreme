"""Output-first KNG. Use delivered new frames, never native*multiplier.
Power changes are bounded and reversible. A repeated display refresh
does not count as a new frame. No ML decision may prevent a retry.
"""
from statistics import median
from .kng_battery_cycle import BatteryCycle
from .neural_governor import features,finite

class OutputCycle(BatteryCycle):
    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.refresh=None
        self.response_until=-1e9
        self.response_ref=None
        self.last_good_draw=None

    @staticmethod
    def output_valid(o,output,refresh):
        return (finite(output) and finite(refresh) and refresh>0 and
                0<=output<=refresh*1.10 and finite(o.get("draw")) and o["draw"]>=0)

    def decide_output(self,t,context,o,output,refresh,lo=4.,hi=15.):
        if context!=self.ctx:self.reset(context)
        w=o["tdp"]
        if not all(finite(v) for v in (w,lo,hi)) or lo>hi:return w,"invalid-limit"
        if self.last_w is not None and abs(w-self.last_w)>.05:self.reset(context)
        gap=self.last_t is not None and t!=self.last_t+1
        self.last_t=t;self.last_w=w
        if w>hi+.05:self.tx=None;return hi,"safety-limit"
        if gap or not self.output_valid(o,output,refresh):
            self.clean=self.quiet=0;self.rows.clear();self.hist.clear();self.low_since=None
            if self.tx and self.tx[0] in ("probe","undo"):
                return min(hi,self.tx[2]),"probe-no-data" if self.tx[0]=="probe" else "loan-undo-rollback"
            self.tx=None
            return w,"missing-output"
        # Normalize to the actual refresh rate, but train/infer with the
        # original native and pace telemetry, never substituted values.
        self.refresh=refresh
        ratio=min(1.,output/refresh)
        target=88/90
        tolerance=85/90
        low=80/90
        draw=o["draw"]
        r=(w,draw,ratio)
        self.rows.append(r)
        self.clean=self.clean+1 if ratio>=target else 0
        self.low_since=(t if self.low_since is None else self.low_since) if ratio<tolerance else None
        if self.ensemble:
            self.hist.append(features(**o))
        binding=draw>=w-1.2
        if self.tx:
            kind,start,old,new,pre,samples=self.tx
            if abs(w-new)>.05:self.tx=None
            elif kind=="probe":
                samples.append(r)
                # Isolated spikes and 85-87 FPS are not rollback evidence.
                # Compare sustained delivered deficit to the previous level.
                last=samples[-3:]
                hard=len(last)>=2 and all(x[2]<low for x in last[-2:])
                bad=len(last)==3 and all(x[2]<tolerance for x in last)
                if hard or bad:
                    return min(hi,old),"probe-rollback"
                if len(samples)>=5:
                    q=samples[-5:]
                    if ratio>=tolerance and sum(x[2]>=tolerance for x in q)>=4 and sum(x[2] for x in q)/5>=86/90:
                        self.tx=None;self.counts["accepted"]+=1
                        self.rejects=0
                        self.last_good_draw=max(x[1] for x in q)
                    elif len(samples)>=8:return min(hi,old),"probe-timeout"
                    else:return w,"probe-monitor"
                else:return w,"probe-monitor"
            elif kind=="raise":
                samples.append(r)
                if len(samples)<4:return w,"response-settle"
                self.tx=None
                gain=median(x[2] for x in samples)-pre[2]
                if gain<2/90 and ratio<target:
                    self.response_ref=(median(x[1] for x in samples),median(x[2] for x in samples))
                    self.response_until=t+18
                    if max(x[1] for x in samples)<=old-1.1 and old>=lo:
                        return old,"ineffective-loan-release"
            elif kind=="undo":
                samples.append(r)
                if len(samples)>=2 and all(x[2]<pre[2]-3/90 for x in samples[-2:]):
                    return min(hi,old),"loan-undo-rollback"
                if len(samples)<4:return w,"loan-undo-monitor"
                self.tx=None;self.retry_at=t+6
        if t-self.last_write<2:return w,"settle"
        rows=list(self.rows)
        q=rows[-5:]
        if ratio<tolerance:
            if w>=hi-.05:return w,"ceiling"
            sustained=len(q)>=4 and sum(x[2]<tolerance for x in q)>=4
            hard=len(q)>=3 and all(x[2]<low for x in q[-3:])
            ineffective=(self.response_ref is not None and t<self.response_until and
                         abs(draw-self.response_ref[0])<.9 and abs(ratio-self.response_ref[1])<.05)
            if sustained and not ineffective and t-self.last_raise>=5 and (binding or (hard and t-self.last_raise>=10)):
                return min(hi,w+1),"output-recovery"
            if (sustained and not ineffective and not binding and t-self.last_raise>=15 and
                self.low_since is not None and t-self.low_since>=10):
                return min(hi,w+1),"output-recovery"
            return w,"output-deficit-confirm"
        if w<=lo+.05 or t<self.retry_at:return w,"hold"
        q=rows[-4:]
        if len(q)<4 or sum(x[2]>=tolerance for x in q)<3 or median(x[2] for x in q)<86/90:
            return w,"output-evidence"
        spare=w-max(x[1] for x in q)
        # With good delivered FPS, continuously challenge the power level.
        # At a genuine floor, longer retries avoid repeated visible dips.
        dwell=4 if spare>=1.8 else 7 if spare>=.8 else 12
        if t-self.last_write<dwell:return w,"cycle-dwell"
        next_w=max(lo,w-1)
        p=self.predict(o,next_w) if self.ensemble and len(self.hist)==12 and 2<=o["mult"]<=3 else None
        if p and p["max"][5]>.65 and p["mean"][1]>.10 and t-self.last_write<dwell+2:
            self.counts["risk_veto"]+=1
            return w,"risk-defer"
        return next_w,"output-cycle-release"

    def applied_output(self,t,old,new,reason,o,output,refresh):
        if abs(new-old)<.05:return
        self.counts[reason]+=1
        self.last_write=t;self.last_w=new
        self.rows.clear();self.clean=self.quiet=0;self.low_since=None
        self.tx=None
        if new>old:self.last_raise=t
        if reason in ("probe-rollback","probe-timeout","probe-no-data"):
            genuine=self.output_valid(o,output,refresh) and o["draw"]>=old-1.2 and output/refresh<85/90
            self.rejects=min(3,self.rejects+1) if genuine else 0
            self.retry_at=t+(min(22,10+4*self.rejects) if genuine else 5)
            return
        if reason=="loan-undo-rollback":
            self.retry_at=t+10;return
        if not self.output_valid(o,output,refresh):return
        pre=(old,o["draw"],min(1.,output/refresh))
        if reason=="ineffective-loan-release":
            self.tx=("undo",t,old,new,pre,[])
        elif new<old and reason=="output-cycle-release":
            self.tx=("probe",t,old,new,pre,[])
        elif new>old and reason=="output-recovery":
            self.tx=("raise",t,old,new,pre,[])
