"""RC2 Hotfix 10: measured output AND native cap, stability-first cyclic search.

One watt at a time; the actual display count is never inferred from native
FPS. A 0.5 FPS native measurement tolerance handles one-second quantization.
Missing/ambiguous telemetry is not proof of failure or success.
"""
from statistics import median
from .kng_battery_cycle import BatteryCycle
from .neural_governor import finite

class OutputCycle(BatteryCycle):
    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.mode=mode
        self.refresh=None
        self.misses=0
        self.response_until=-1e9
        self.response_ref=None

    @staticmethod
    def output_valid(o,output,refresh,upper=None):
        if upper is None:upper=output
        return (finite(output) and finite(upper) and finite(refresh) and refresh>0
                and 0<=output<=upper<=refresh*1.10
                and upper-output<=min(5.,refresh*.06)+1e-6
                and finite(o.get("real")) and o["real"]>=0
                and finite(o.get("cap")) and o["cap"]>0)

    @staticmethod
    def good(r):
        # row: watt, draw, confirmed output ratio, possible output ratio,
        # native FPS, native cap. A 29.5 reading rounds to the 30 FPS target.
        return r[2]>=88/90 and r[4]>=r[5]-.5

    @staticmethod
    def bad(r):
        return r[3]<88/90 or r[4]<r[5]-.5

    @staticmethod
    def severe(r):
        return r[3]<65/90 or r[4]<.80*r[5]

    def decide_output(self,t,context,o,output,refresh,lo=4.,hi=15.,upper=None):
        if context!=self.ctx:self.reset(context)
        w=o["tdp"]
        if not all(finite(v) for v in (w,lo,hi)) or lo>hi:return w,"invalid-limit"
        if self.last_w is not None and abs(w-self.last_w)>.05:self.reset(context)
        gap=self.last_t is not None and t!=self.last_t+1
        self.last_t=t;self.last_w=w
        if w>hi+.05:self.tx=None;return hi,"safety-limit"
        if gap or not self.output_valid(o,output,refresh,upper):
            self.misses+=1
            self.clean=self.quiet=0;self.low_since=None
            if self.misses<3 and not gap and (not self.tx or t-self.tx[1]<12):
                return w,"missing-output-hold"
            self.rows.clear();self.hist.clear()
            if self.tx and self.tx[0] in ("probe","undo"):
                return min(hi,self.tx[2]),"probe-no-data" if self.tx[0]=="probe" else "loan-undo-rollback"
            self.tx=None
            return w,"missing-output"
        self.misses=0
        self.refresh=refresh
        ratio=min(1.,output/refresh)
        high=min(1.,(output if upper is None else upper)/refresh)
        draw=o.get("draw")
        draw=draw if finite(draw) and draw>0 else None
        r=(w,draw,ratio,high,o["real"],o["cap"])
        self.rows.append(r)
        self.clean=self.clean+1 if self.good(r) else 0
        self.low_since=(t if self.low_since is None else self.low_since) if self.bad(r) else None
        binding=draw is None or draw>=w-1.2
        if self.tx:
            kind,start,old,new,pre,samples=self.tx
            if abs(w-new)>.05:self.tx=None
            elif kind=="probe":
                samples.append(r)
                # Allow a brief clock transition. Never accept a lower
                # watt on an unchanged but sub-target FPS baseline.
                if len(samples)>=2 and all(self.severe(x) for x in samples[-2:]):
                    return min(hi,old),"probe-rollback"
                q=samples[-5:]
                if (len(q)>=4 and self.good(r) and
                    sum(self.good(x) for x in q)>=4 and all(self.good(x) for x in q[-2:])
                    and t-start>=4):
                    self.tx=None;self.counts["accepted"]+=1;self.rejects=0
                    self.last_good_draw=max((x[1] for x in q if x[1] is not None),default=None)
                elif t-start>=12:
                    return min(hi,old),"probe-timeout"
                else:return w,"probe-monitor"
            elif kind=="raise":
                samples.append(r)
                if len(samples)<5:return w,"response-settle"
                self.tx=None
                # An increase can be useful for either metric; do not
                # undo it merely because output was already adequate.
                out_gain=median(x[3] for x in samples)-pre[2]
                native_gain=median(x[4] for x in samples)-pre[4]
                if not any(self.good(x) for x in samples) and out_gain<2/90 and native_gain<.5:
                    draws=[x[1] for x in samples if x[1] is not None]
                    if draws:
                        self.response_ref=(median(draws),median(x[2] for x in samples),median(x[4] for x in samples))
                        self.response_until=t+18
                    if len(draws)==len(samples) and max(draws)<=old-1.1 and old>=lo:
                        return old,"ineffective-loan-release"
            elif kind=="undo":
                samples.append(r)
                if len(samples)>=2 and all(x[3]<pre[2]-2/90 or x[4]<pre[4]-.5 for x in samples[-2:]):
                    return min(hi,old),"loan-undo-rollback"
                if len(samples)<5:return w,"loan-undo-monitor"
                self.tx=None;self.retry_at=t+8
        if t-self.last_write<4:return w,"settle"
        rows=list(self.rows)
        q=rows[-7:]
        if self.bad(r):
            if w>=hi-.05:return w,"ceiling"
            sustained=len(q)>=6 and sum(self.bad(x) for x in q)>=5
            hard=len(q)>=3 and all(self.severe(x) for x in q[-3:])
            ineffective=(draw is not None and self.response_ref is not None and t<self.response_until and
                         abs(draw-self.response_ref[0])<.9 and abs(ratio-self.response_ref[1])<.03
                         and abs(r[4]-self.response_ref[2])<.75)
            if not ineffective and binding and t-self.last_raise>=6 and (sustained or hard):
                return min(hi,w+1),"output-recovery"
            if (sustained and not ineffective and not binding and t-self.last_raise>=18 and
                self.low_since is not None and t-self.low_since>=12):
                return min(hi,w+1),"output-recovery"
            return w,"output-deficit-confirm"
        # Autopilot is quality-led: save at most three watts of the
        # user's ceiling, with a much slower search than Battery.
        # This is a descent target, not a safety floor or forced raise.
        descent_floor=max(lo,hi-3.) if self.mode=="autopilot" else lo
        if not self.good(r) or w<=descent_floor+.05 or t<self.retry_at:return w,"hold"
        q=rows[-5:]
        if len(q)<4 or sum(self.good(x) for x in q)<4 or not all(self.good(x) for x in q[-2:]):
            return w,"output-evidence"
        spare=w-max(x[1] for x in q) if all(x[1] is not None for x in q) else 0.
        # Half the previous nominal descent frequency: 4/6 vs 2/3.
        dwell=(16 if spare>=1.5 else 24) if self.mode=="autopilot" else (4 if spare>=.8 else 6)
        if self.mode=="autopilot":
            # The initial context has no prior write; require a genuine
            # stable dwell before competing with the point pilot.
            if self.clean<dwell:return w,"autopilot-quality-dwell"
            if self.last_write<=-1e8 and t<dwell:return w,"autopilot-quality-dwell"
        if t-self.last_write<dwell:return w,"cycle-dwell"
        return max(descent_floor,w-1),"output-cycle-release"

    def applied_output(self,t,old,new,reason,o,output,refresh,upper=None):
        if abs(new-old)<.05:return
        self.counts[reason]+=1
        self.last_write=t;self.last_w=new
        self.rows.clear();self.clean=self.quiet=0;self.low_since=None
        self.tx=None
        if new>old:self.last_raise=t
        if reason in ("probe-rollback","probe-timeout","probe-no-data"):
            genuine=reason!="probe-no-data"
            self.rejects=min(3,self.rejects+1) if genuine else 0
            self.retry_at=t+((min(48,24+8*self.rejects) if genuine else 8)
                             if self.mode=="autopilot" else (min(16,8+4*self.rejects) if genuine else 4))
            return
        if reason=="loan-undo-rollback":
            self.retry_at=t+12;return
        if not self.output_valid(o,output,refresh,upper):return
        pre=(old,o.get("draw"),min(1.,output/refresh),min(1.,(output if upper is None else upper)/refresh),o["real"],o["cap"])
        if reason=="ineffective-loan-release":
            self.tx=("undo",t,old,new,pre,[])
        elif new<old and reason in ("output-cycle-release","output-warm-start"):
            self.tx=("probe",t,old,new,pre,[])
        elif new>old and reason=="output-recovery":
            self.tx=("raise",t,old,new,pre,[])
