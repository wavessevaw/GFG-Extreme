"""Headroom and fast native-FPS recovery for Predictive Lite, handheld Battery.

The existing Governor owns the actuator, SteamOS ceiling, thermal guard and
restore journal. Only propose a measured one-watt step. The output count can
be high even when a large part of it is extrapolation.
"""
from .kng_output_cycle import OutputCycle
from .neural_governor import finite


class PredictiveBattery(OutputCycle):
    reserve_floor = 11.0
    confirm_ticks = 8

    def __init__(self, ensemble, mode="battery"):
        super().__init__(ensemble, mode)
        self.short = 0
        self.display_short = 0
        self.crisis = 0
        self.spare = self.unmetered = 0
        self.unresponsive_until = -1
        self.quality_ok = False

    def decide_output(self, t, context, o, output, refresh, lo=4., hi=15., upper=None):
        w = o["tdp"]
        if not all(finite(v) for v in (w, lo, hi)) or lo > hi:
            return w, "invalid-limit"
        if context != self.ctx or (self.last_w is not None and abs(w-self.last_w) > .05):
            self.reset(context)
        gap = self.last_t is not None and t != self.last_t + 1
        self.last_t, self.last_w = t, w
        if w > hi + .05:
            self.tx = None
            return hi, "safety-limit"
        cap, real, pace, draw = o["cap"], o["real"], o["pace"], o["draw"]
        native = not gap and finite(cap) and cap > 0 and finite(real) and real >= 0
        valid = native and self.output_valid(o, output, refresh, upper)
        self.misses = 0 if valid else self.misses + 1
        struggling = native and real < cap - 1.
        severe = native and real <= cap * .86
        display_bound = (valid and (upper if upper is not None else output) < refresh*.93
                         and o["pressure"] and finite(draw) and draw >= w - 1.4)
        self.display_short = self.display_short + 1 if display_bound else 0
        self.short = self.short + 1 if struggling else 0
        self.crisis = self.crisis + 1 if severe else 0
        # A partial output count or a clock gap cannot qualify a lower
        # setting. Retain the native guard when output alone is unknown.
        self.quality_ok = (valid and real >= cap - .5 and output >= refresh * (88/90)
                           and finite(pace) and pace >= .97 and not o["pressure"]
                           and not o["warm"])
        self.clean = self.clean + 1 if self.quality_ok else 0
        has_draw = finite(draw) and draw > 0
        headroom = w - draw if has_draw else None
        self.spare = self.spare + 1 if self.quality_ok and has_draw and headroom >= 1.6 else 0
        self.unmetered = self.unmetered + 1 if self.quality_ok and not has_draw else 0
        if self.tx:
            kind, start, old, target, pre, samples = self.tx
            if kind == "probe":
                # Never leave a 20–25 FPS sample at a newly lowered limit
                # while waiting for the old twelve-second acceptance window.
                if severe or self.short >= 2 or o["pressure"] or (valid and output < .83*refresh):
                    return min(hi, old), "probe-rollback"
                if gap or self.misses >= 2:
                    return min(hi, old), "probe-no-data"
                if self.clean >= self.confirm_ticks:
                    self.counts["accepted"] += 1
                    self.rejects = 0
                    self.tx = None
                elif t - start >= 12:
                    return min(hi, old), "probe-timeout"
                else:
                    return w, "probe-monitor"
            elif kind == "raise":
                if native:
                    samples.append((real, headroom))
                if not native or t-start >= 5:
                    self.tx = None
                elif len(samples) < 2:
                    return w, "response-settle"
                elif self.crisis >= 2 and (headroom is None or headroom < 1.4 or real > pre[4]+.5):
                    self.tx = None
                elif len(samples) < 4:
                    return w, "response-settle"
                else:
                    self.tx = None
                    if all(d is not None and d >= 2. and fps < pre[4]+.5 for fps,d in samples):
                        self.unresponsive_until = t + 20
        if not native:
            return w, "missing-output"
        if struggling or self.display_short >= 4:
            if w >= hi-.05:
                return w, "ceiling"
            binding = headroom is None or headroom <= 1.4
            if ((self.crisis >= 2 or self.short >= 4 or self.display_short >= 4) and t-self.last_write >= 2
                    and (binding or (t >= self.unresponsive_until and self.short >= 5))):
                return min(hi, w+1.), "output-recovery"
            return w, "native-deficit-confirm"
        if not self.quality_ok or t < self.retry_at:
            return w, "hold"
        floor = max(lo, min(self.reserve_floor, hi))
        if w <= floor+.05:
            return w, "reserve"
        # A historic low median may shorten the first dwell with measured
        # spare power. It is never a direct multi-watt destination.
        hint = o.get("hint")
        early = finite(hint) and hint+1 <= w-1 and self.spare >= 8
        dwell = 10 if early else 16 if self.spare >= 8 else 32
        if self.clean < dwell or t-self.last_write < dwell:
            return w, "reserve-dwell"
        # One dropped power sample must never look like free headroom.
        if self.spare < 8 and self.unmetered < 32:
            return w, "reserve-draw"
        return max(floor, w-1.), "output-warm-start" if early else "output-cycle-release"

    def applied_output(self, t, old, new, reason, o, output, refresh, upper=None):
        super().applied_output(t, old, new, reason, o, output, refresh, upper)
        self.short = self.crisis = self.spare = self.unmetered = self.display_short = 0
        self.quality_ok = False
        if reason in ("probe-rollback", "probe-timeout", "probe-no-data"):
            self.retry_at = t + (30 if reason == "probe-no-data" else min(180, 45*self.rejects))
        elif reason == "output-recovery":
            self.retry_at = t + 40
