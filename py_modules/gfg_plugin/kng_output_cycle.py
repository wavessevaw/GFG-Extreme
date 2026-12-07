"""Output-first KNG. Use delivered new frames, never native*multiplier.
Hotfix 8: fixed x3 baseline, tolerate the transition before judging a lower watt.
Power changes are bounded and reversible. A repeated display refresh
does not count as a new frame. No ML decision may prevent a retry.
"""
from statistics import median
from .kng_battery_cycle import BatteryCycle
from .neural_governor import finite

class OutputCycle(BatteryCycle):
    def __init__(self,ensemble,mode="battery"):
        super().__init__(ensemble,mode)
        self.refresh=None
        self.misses=0
        self.response_until=-1e9
        self.response_ref=None
        self.last_good_draw=None

    @staticmethod
    def output_valid(o,output,refresh,upper=None):
        if upper is None:upper=output
        return (finite(output) and finite(upper) and finite(refresh) and refresh>0 and
                0<=output<=upper<=refresh*1.10 and upper-output<=min(5.,refresh*.06)+1e-6)

    def decide_output(self,t,context,o,output,refresh,lo=4.,hi=15.,upper=None):
        if context!=self.ctx:self.reset(context)
        w=o["tdp"]
        if not all(finite(v) for v in (w,lo,hi)) or lo>hi:return w,"invalid-limit"
        if self.last_w is not None and abs(w-self.last_w)>.05:self.reset(context)
        gap=self.last_t is not None and t!=self.last_t+1
        self.last_t=t;self.last_w=w
        if w>hi+.05:self.tx=None;return hi,"safety-limit"
        if gap or not self.output_valid(o,output,refresh,upper):
            # Missing output is not poor FPS. Hold, never add evidence.
            # A bounded outage cancels an unverified downward transaction.
            self.misses+=1
            self.clean=self.quiet=0;self.low_since=None
            if self.misses<3 and not gap and (not self.tx or t-self.tx[1]<8):
                return w,"missing-output-hold"
            self.rows.clear();self.hist.clear()
            if self.tx and self.tx[0] in ("probe","relative","undo"):
                return min(hi,self.tx[2]),"probe-no-data" if self.tx[0] in ("probe","relative") else "loan-undo-rollback"
            self.tx=None
            return w,"missing-output"
        self.misses=0
        # Normalize measured new output frames to the actual refresh rate.
        self.refresh=refresh
        ratio=min(1.,output/refresh)
        high=min(1.,(output if upper is None else upper)/refresh)
        target=88/90
        tolerance=85/90
        low=76/90
        draw=o.get("draw")
        draw=draw if finite(draw) and draw>0 else None
        r=(w,draw,ratio,high)
        self.rows.append(r)
        self.clean=self.clean+1 if ratio>=target else 0
        self.low_since=(t if self.low_since is None else self.low_since) if high<tolerance else None
        binding=draw is not None and draw>=w-1.2
        if self.tx:
            kind,start,old,new,pre,samples=self.tx
            if abs(w-new)>.05:self.tx=None
            elif kind=="probe":
                samples.append(r)
                # Isolated spikes and 85-87 FPS are not rollback evidence.
                # Compare sustained delivered deficit to the previous level.
                last=samples[-4:]
                # The APU can take several seconds to settle after a
                # limit change. A temporary 26–28 native FPS or output
                # drop is not proof of an inadequate steady-state limit.
                # Abort early only on a severe sustained output collapse.
                hard=len(last)>=2 and all(x[3]<60/90 for x in last[-2:])
                if hard:
                    return min(hi,old),"probe-rollback"
                if len(samples)>=2:
                    q=samples[-3:]
                    if ratio>=tolerance and sum(x[2]>=tolerance for x in q)>=2:
                        self.tx=None;self.counts["accepted"]+=1
                        self.rejects=0
                        self.last_good_draw=max((x[1] for x in q if x[1] is not None),default=None)
                    elif len(samples)>=8:
                        # After a full observation window, compare the
                        # latest stable output, not the initial dip.
                        # Unknown flips are not negative evidence.
                        if not any(x[3]<tolerance for x in q):
                            self.tx=None;self.retry_at=t+2
                            return w,"probe-uncertain-hold"
                        if (median(x[2] for x in q)>=pre[2]-2/90 and
                            median(x[2] for x in q)>=80/90):
                            self.tx=None;self.counts["accepted"]+=1
                            self.retry_at=t+2
                            return w,"probe-relative-hold"
                        return min(hi,old),"probe-timeout"
                    else:return w,"probe-monitor"
                else:return w,"probe-monitor"
            elif kind=="relative":
                # When the game is already below the output target despite
                # unused power, test one watt down relative to its observed
                # baseline. Do not accept an actual new FPS loss.
                samples.append(r)
                q=samples[-3:]
                if (len(samples)>=6 and len(q)>=2 and all(x[3]<pre[2]-3/90 for x in q[-2:])):
                    return min(hi,old),"probe-rollback"
                if len(samples)>=3 and median(x[2] for x in q)>=pre[2]-2/90:
                    self.tx=None;self.counts["relative_accepted"]+=1
                    self.retry_at=t+2
                    return w,"relative-accepted"
                if t-start>=8:return min(hi,old),"probe-timeout"
                return w,"relative-monitor"
            elif kind=="raise":
                samples.append(r)
                if len(samples)<4:return w,"response-settle"
                self.tx=None
                gain=median(x[3] for x in samples)-pre[2]
                if gain<2/90 and high<target:
                    draws=[x[1] for x in samples if x[1] is not None]
                    if draws:
                        self.response_ref=(median(draws),median(x[2] for x in samples))
                        self.response_until=t+18
                    if len(draws)==len(samples) and max(draws)<=old-1.1 and old>=lo:
                        return old,"ineffective-loan-release"
            elif kind=="undo":
                samples.append(r)
                if len(samples)>=2 and all(x[3]<pre[2]-3/90 for x in samples[-2:]):
                    return min(hi,old),"loan-undo-rollback"
                if len(samples)<4:return w,"loan-undo-monitor"
                self.tx=None;self.retry_at=t+6
        if t-self.last_write<2:return w,"settle"
        rows=list(self.rows)
        q=rows[-7:]
        # A low absolute FPS value is not proof that power is insufficient.
        # With four comparable measurements and >=2 W of unused capacity,
        # challenge even a degraded output point. This prevents a false
        # permanent ceiling for CPU/engine-limited or capped games.
        rel=rows[-4:]
        if (ratio<tolerance and w>lo+.05 and t>=self.retry_at and t-self.last_write>=4
                and len(rel)==4
                and max(x[2] for x in rel)-min(x[2] for x in rel)<=4/90
                and min(x[2] for x in rel)>=45/90
                and ((all(x[1] is not None and x[1]<=w-2.0 for x in rel)
                      and max(x[1] for x in rel)-min(x[1] for x in rel)<=1.0)
                     or (high<tolerance and min(x[2] for x in rel)>=80/90
                         and finite(o.get("real")) and o["real"]>=.96*o["cap"]))):
            return max(lo,w-1),"output-relative-release"
        if high<tolerance:
            if w>=hi-.05:return w,"ceiling"
            sustained=len(q)>=6 and sum(x[3]<tolerance for x in q)>=5
            hard=len(q)>=3 and all(x[3]<low for x in q[-3:])
            ineffective=(draw is not None and self.response_ref is not None and t<self.response_until and
                         abs(draw-self.response_ref[0])<.9 and abs(ratio-self.response_ref[1])<.05)
            if not ineffective and binding and t-self.last_raise>=6 and (sustained or hard):
                return min(hi,w+1),"output-recovery"
            if (sustained and not ineffective and not binding and t-self.last_raise>=18 and
                self.low_since is not None and t-self.low_since>=12):
                return min(hi,w+1),"output-recovery"
            return w,"output-deficit-confirm"
        if ratio<tolerance or w<=lo+.05 or t<self.retry_at:return w,"hold"
        q=rows[-3:]
        if len(q)<2 or sum(x[2]>=tolerance for x in q)<2:
            return w,"output-evidence"
        spare=w-max(x[1] for x in q) if all(x[1] is not None for x in q) else 0.
        # One watt after two fresh successful observations. At full
        # draw, allow three seconds. No ML veto, no permanent floor.
        dwell=2 if spare>=.8 else 3
        if t-self.last_write<dwell:return w,"cycle-dwell"
        return max(lo,w-1),"output-cycle-release"

    def applied_output(self,t,old,new,reason,o,output,refresh,upper=None):
        if abs(new-old)<.05:return
        self.counts[reason]+=1
        self.last_write=t;self.last_w=new
        self.rows.clear();self.clean=self.quiet=0;self.low_since=None
        self.tx=None
        if new>old:self.last_raise=t
        if reason in ("probe-rollback","probe-timeout","probe-no-data"):
            genuine=self.output_valid(o,output,refresh,upper) and finite(o.get("draw")) and o["draw"]>=old-1.2 and (output if upper is None else upper)/refresh<85/90
            self.rejects=min(3,self.rejects+1) if genuine else 0
            self.retry_at=t+(min(8,4+2*self.rejects) if genuine else 2)
            return
        if reason=="loan-undo-rollback":
            self.retry_at=t+8;return
        if not self.output_valid(o,output,refresh,upper):return
        pre=(old,o.get("draw"),min(1.,output/refresh),min(1.,(output if upper is None else upper)/refresh))
        if reason=="ineffective-loan-release":
            self.tx=("undo",t,old,new,pre,[])
        elif new<old and reason=="output-cycle-release":
            self.tx=("probe",t,old,new,pre,[])
        elif new<old and reason=="output-relative-release":
            self.tx=("relative",t,old,new,pre,[])
        elif new>old and reason=="output-recovery":
            self.tx=("raise",t,old,new,pre,[])
