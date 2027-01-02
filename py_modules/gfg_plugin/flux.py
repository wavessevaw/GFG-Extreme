"""Flux. One neural risk prior, one bounded experiment, no independent TDP writer."""
from __future__ import annotations

import math
from pathlib import Path
import statistics
from .flux_weights import MODEL


def configured(settings):
    """Read the compatibility opt-out once per Decky load."""
    path = getattr(settings, "path", None)
    if not isinstance(path, (str, Path)):
        return True
    try:
        return not (Path(path).parent / "legacy-governor").exists()
    except OSError:
        return False


def finite(x):
    return type(x) in (float, int) and -1e15 < x < 1e15 and math.isfinite(x)


def risk(features):
    h = [math.tanh(b + sum(a*x for a, x in zip(row, features)))
         for b, row in zip(MODEL["b"], MODEL["w"])]
    logit = MODEL["bias"] + sum(a*x for a, x in zip(MODEL["out"], h))
    return 1/(1+math.exp(-logit))


def attach(sample, st, rates, live, refresh, confirmed):
    """No step based on nominal FPS, stale policy echoes or unknown flips."""
    sample.update(flux=True, flux_ns=st.get("time_ns"), hz=refresh, menu=bool(st.get("steam_ui")),
                  delivered=live.get("fps"), cut_repeat=(rates or {}).get("flip_cut", 0),
                  flux_valid=bool(confirmed and sample["pace_required"] and rates
                                  and "flip_real" in rates and not rates["flip_unknown"]
                                  and not rates.get("unsupported")))


class Flux:
    def __init__(self):
        self.promotion = None
        self.enabled = False
        self.mode = None
        self.trial = None
        self.last_ns = self.last_tick = None
        self.last_hot = self.last_raise = -math.inf
        self.rows = []
        self.reason = "idle"
        self.score = None
        self.failures = {}
        self.accepted = self.rejected = self.aborted = 0

    def snapshot(self):
        return dict(state=self.reason, risk=self.score, accepted=self.accepted,
                    rejected=self.rejected, interrupted=self.aborted,
                    return_w=self.trial[0] if self.trial else None)

    def clear(self, g, why):
        self.rows.clear()
        self.reason = why
        self.score = None
        if self.enabled:
            g.stable = False
            g.last = {"ok": None, "reason": "flux-"+why}

    def abort(self, g, now, reason, failed=False):
        self.clear(g, reason)
        if self.trial is None:
            return True
        old, *_ = self.trial
        restore = min(g._top(), old)
        if g.owned and not g.paused and abs(g.tdp-restore) >= .05:
            if not g._write(restore, "flux-"+reason, force=True):
                self.reason = "restore-pending"
                return False
            if abs(g.tdp-restore) > .25:
                self.reason = "restore-pending"
                return False
        if failed:
            n = self.failures.get(old, (0,0))[0] + 1
            self.failures[old] = (n, now + min(600., 45.*2**min(4,n-1)))
            self.rejected += 1
        else:
            self.aborted += 1
        self.trial = None
        return True

    def prepare(self, g, sample, now, temp, objective, hot):
        """Called inside the actuator lease, before a mode can change its cap."""
        if not self.enabled:
            return False
        if not g.owned or g.paused or g.external_at is not None or g._verified().get("external_change"):
            # Never write across a manual change. Let the owner's pause/reclaim logic run.
            self.promotion = None
            self.trial = None
            self.clear(g, "external")
            return False
        if finite(temp) and temp >= hot:
            # Drop the rollback target before thermal control, which can only lower power.
            self.promotion = None
            self.trial = None
            self.clear(g, "thermal")
            g.cool_since = None
            if temp >= 97:
                g._thermal(now, temp)
            elif now-self.last_hot >= 8. or (g.thermal_ceiling is not None and g.tdp > g.thermal_ceiling+.05):
                if now-self.last_hot >= 8.:
                    self.last_hot = now
                    g.thermal_ceiling = max(g._limits()["low"], min(g.tdp,g._top())-1.)
                g._write(g.thermal_ceiling, "flux-thermal")
            return True
        signature = (objective, sample.get("cap"), sample.get("epoch"), sample.get("ac"), sample.get("dock"))
        if self.reason == "restore-pending":
            self.abort(g,now,"retry",True)
            return True
        if (signature != self.mode or sample.get("hold_ceiling") or sample.get("experiment")
                or sample.get("probe_active")):
            if not self.abort(g,now,"context"):
                return True
            if not self.mode or self.mode[:2] != signature[:2]:
                self.failures.clear()
            self.mode = signature
        return False

    def promotion_step(self, g, sample, now):
        """One short TDP grant per higher-base trial. Never stack it with a cut."""
        target = sample.get("climb_target")
        if self.promotion is not None:
            point, prior, started = self.promotion
            if target == point and 0 <= now-started < 9:
                return
            accepted = (g.objective == "autopilot" and sample.get("cap") == point
                        and sample.get("flux_valid") and now-started < 9)
            # Do not undo thermal control or take power back from Quality.
            if (not accepted and g.objective != "quality" and finite(g.tdp) and g.tdp > prior + .05
                    and not g._write(prior, "flux-climb-return")):
                return
            self.promotion = None
            return
        if (target in (35, 40, 45) and sample.get("climb_ready")
                and not self.trial and not g.warm and g.thermal_ceiling is None
                and g.objective == "autopilot" and finite(g.tdp)):
            prior = g.tdp
            if g._write(min(g._top(), prior + 3.), "flux-climb"):
                self.promotion = (target, prior, now)
                self.reason = "testing-higher-base"

    def tick(self, g, s, now, temp):
        watts, cap = g.tdp, g.cap
        if s.get("experiment") or s.get("probe_active") or not finite(watts):
            self.abort(g, now, "busy")
            return
        ns = s.get("flux_ns")
        if type(ns) is not int or ns <= 0 or not finite(temp) or not 1 <= temp < 85:
            self.abort(g, now, "no-sensors")
            return
        if s.get("menu"):
            self.abort(g,now,"menu")
            return
        if self.last_ns == ns and self.last_tick is not None and 0 <= now-self.last_tick < 2.2:
            return
        gap = self.last_tick is not None and (not 0 < now-self.last_tick < 2.6
                or not 0 < ns-self.last_ns < 2_600_000_000)
        self.last_ns, self.last_tick = ns, now
        fps, pace, draw, out, hz = (s.get(k) for k in ("real","pace","draw_w","delivered","hz"))
        if (gap or not s.get("flux_valid") or not all(finite(v) for v in (fps, pace, out, hz))
                or not 30 <= hz <= 360 or not 0 <= pace <= 1.001 or not 0 <= fps <= 2*hz or not 0 <= out <= 1.1*hz
                or s.get("cut_repeat")):
            self.abort(g, now, "unknown")
            return
        economy = g.objective in ("battery","autopilot") and 27 <= cap <= 30 and 80 <= hz <= 90 and not s.get("manual")
        floor = 27. if economy else cap*(.97 if g.objective == "balanced" else .96)
        minimum = .90 if economy else .95
        # Both unique output and timely presentation have to survive a trial.
        pace = min(pace, out/hz)
        fault = (s.get("over_budget") or 0) >= 1 or (s.get("ring_miss") or 0) > 0
        valid_draw = finite(draw) and 0 < draw <= 35
        row = (fps, pace, draw if valid_draw else None, fault)
        if self.trial:
            old, before, previous, power, start, ready, target = self.trial
            if (not valid_draw or now-start > 12 or abs(watts-target)>.25):
                self.abort(g,now,"unverified",True)
                return
            if fault or fps < floor-1.25 or pace < minimum-.045:
                self.abort(g,now,"drop",True)
                return
            if economy and now >= ready and (fps < 26.75 or pace < minimum-.005):
                self.abort(g,now,"native-floor",True)
                return
            if now < ready:
                return
        self.rows.append(row)
        self.rows = self.rows[-8:]
        bad = lambda r: r[0] < floor-.45 or r[1] < minimum-.015 or r[3]
        short = ((len(self.rows)>=3 and sum(map(bad,self.rows[-3:]))>=2)
                 or fps < floor*.83 or pace < .78)
        if short:
            if self.trial:
                self.abort(g,now,"revert",True)
                return
            # Protect recovery even when APU draw telemetry is missing.
            self.clear(g,"recovery")
            if now-self.last_raise >= 2. and watts < g._top()-.05:
                self.last_raise = now
                g._write(min(g._top(), watts+(3 if fps < floor*.83 else 2)), "flux-recovery")
            return
        n = len(self.rows)
        if n < (5 if self.trial else 7):
            self.reason = "validating" if self.trial else "sampling"
            return
        real = statistics.mean(r[0] for r in self.rows)
        timed = statistics.mean(r[1] for r in self.rows)
        scatter = statistics.pstdev(r[0] for r in self.rows)
        measured = [r[2] for r in self.rows if r[2] is not None]
        draw = statistics.median(measured) if len(measured)==n else None
        ok = (real >= floor and timed >= minimum and not any(r[3] for r in self.rows))
        if self.trial:
            # No ratcheting beyond the floor, no trading a measurable FPS loss
            # for a limit change that failed to change measured APU draw.
            no_gain = draw is None or (draw > power-.15 and
                       (before-real > .45 or previous-timed > .01))
            # At 90 Hz with 30 native requested, allow a measured 27–30 band.
            # Keep the cadence guard tight for manual and 60 Hz operation.
            allowed = min(.060, (before-floor)/cap+.01) if economy else .025
            if (not ok or (previous >= .97 and timed < .94) or previous-timed > allowed or before-real > (1.85 if economy else 1.2)
                    or no_gain or (economy and real < 27.3 and before-real > .45)):
                self.abort(g,now,"regression",True)
                return
            self.trial = None
            self.accepted += 1
            self.failures.pop(old,None)
            self.rows.clear()
            self.reason = "accepted"
            g._note("flux-accepted",watts=watts,real=real,pace=timed,draw_w=draw,prior_w=power)
            return
        self.reason = "hold"
        g.last = dict(ok=ok, reason="flux-hold", real=real, pace=timed, draw=draw)
        if not ok:
            g.stable = False
            # Sustained small misses must not get stuck just below the floor.
            if (real < floor-.1 or timed < minimum-.005) and watts < g._top()-.05:
                self.clear(g,"recover-margin")
                g._write(watts+1,"flux-margin")
            return
        if (now-g.changed_at>=24 and not g.warm and draw is not None and g.thermal_ceiling is None):
            g.stable, g.stable_cap, g.stable_tdp = True, cap, watts
        if (draw is None or temp>=82 or watts-1 < max(5.,g._limits()["low"])
                or now < self.failures.get(watts,(0,0))[1] or now-g.changed_at<7
                or scatter>.85 or min(r[1] for r in self.rows)<minimum-.02
                or min(r[0] for r in self.rows)<floor-.8):
            return
        x = [(min(cap,real)-floor)/3,(timed-.90)*10,scatter,
             max(0.,min(1.3,(watts-draw)/2)),10/watts,cap/45]
        self.score = round(risk(x),5)
        threshold = .65 if economy else (.32 if g.objective=="balanced" else .48)
        if (self.score > threshold or (economy and real < 28.9 and draw > watts-.85)
                or (economy and real < 29.35 and watts <= 11 and draw > watts-.85)):
            self.reason = "risk-hold"
            return
        # Only skip unused headroom, never the controlled one-watt step at the knee.
        target = watts-1
        if self.score < .12 and max(measured) < watts-3 and timed >= .97:
            target = max(5., g._limits()["low"], math.ceil(max(measured)+1.), watts-3)
        if g._write(target,"flux-probe"):
            self.trial = (watts,real,timed,draw,now,now+2.,target)
            self.rows.clear()
            g.stable = False
            self.reason = "validating"
            if abs(g.tdp-target)>.25:
                self.abort(g,now,"readback",True)
