"""Flux manages supported Extreme 5 Gamescope sessions. The classic policy
below remains available for earlier runtime protocols. Only this actuator
owner may change TDP, whichever policy is active.

Classic Power Governor: the lowest TDP at which the game still holds its frame cap.

KEDAVRA holds the game at a base frame cap (the one Auto picked, the player's Custom cap, or
refresh / multiplier). Below the cap the game cannot run faster anyway, so watts above what it
needs to hold the cap only make heat. GFG 2.x's rule, "up fast, down carefully, all session
long", drives the TDP (slowPPT/fastPPT, through steamos-manager or sysfs):

  start      Battery 10 W, Balanced 12 W (or one watt above what held last time), Quality the
             player's TDP. The pilot's measurement and trials run at the player's TDP.
  down       an 8 s window that holds (game at >= 97 % of the cap, pace >= 99 %, no ring misses,
             generation on budget, temperature fine) steps down. The step follows the headroom:
             when the APU draws clearly less than the limit, the limit goes straight to the draw
             plus a margin; before the first failure of a session 2 W per 5 s window, then 1 W.
  up fast    every second: the last 3 s short of the cap while the draw sits at the limit (the
             limit is what holds the game back) -> the last level that held at once, or +2 W
             (+3 W when far short). A step that failed is a floor for this point that expires
             (5 min, doubling to 30 min when the same level fails again).
  re-probe   Battery/Autopilot independently test 1 W below a stable point, with bounded\n             retry delays; Balance/Quality retain the original policy.

Smoothness always wins: a window that fails is never answered with fewer watts. Quality never
probes down. Balanced keeps one extra watt above the lowest TDP that failed. Without a cap
(frame generation off, or Auto still deciding) the Governor only watches. While Power Split or
the GPU clock ceiling tries a step ("experiment"), the TDP does not probe down.

Safety: the player's own TDP when the Governor took over is the ceiling and comes back when
the game ends or the plugin stops; a TDP changed outside GFG (Steam's slider) pauses the
Governor for the rest of the session; 90 C and above (where the APU starts to throttle) lowers
the ceiling 1 W per window, 97 C goes to the minimum at once, and the ceiling comes back after
30 s under 85 C.
"""
from __future__ import annotations

import math
from .flux import Flux
import statistics
import time
from collections import deque
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

WINDOW_S = 8.0
FAST_WINDOW_S = 5.0
SETTLE_S = 2.0
ACT_CACHE_S = 0.5          # actuator readings reused within one service tick
LEARN_AFTER_S = 60.0
STEP_DOWN_W = 1.0
FAST_STEP_W = 2.0
# Autopilot (user, 3.0.4): starts at 15 W and measures; tolerates 5-8 % dips (3.1.1) of the game's
# frame rate (watts come back only for a deeper fall); targets 12 W, ideally 9-10 W.
START_W = {"battery": 10.0, "balanced": 12.0, "autopilot": 15.0}
# Autopilot and Battery: a small dip is no reason for watts. 3.0.9 allowed 12 %; the user (3.1.1)
# narrowed it to 5-8 %: frames and pace may dip 7 % before a window fails.
HOLD_RATIO = {"autopilot": 0.93, "battery": 0.93}   # window vs cap that still holds (default 0.97)
SHORT_RATIO = {"autopilot": 0.93, "battery": 0.93}  # fast guard: under this share of the cap -> watts back
PACE_RATIO = {"autopilot": 0.93, "battery": 0.93}   # pace that still holds (default PACE_MIN)
# ... but a dip is only tolerated, never the place to settle: a step down needs a window at
# >= 95 % of the cap. Between the two the TDP stays where it is.
DOWN_RATIO = 0.95
# Autopilot: a short sharp drop is no reason for watts (user, 3.0.4). The fast guard needs the
# drop to last: 5 of the last 6 seconds short; windows judge the median, not the mean.
SUSTAIN_S = 6
# 2.1.6's p5 rule: a window steps down only while its low end (p5 of the 1 s readings) stays near
# the cap. A dip that deep is no reason for watts, but no reason to take more away either.
P5_RATIO = {"autopilot": 0.92, "battery": 0.92}   # default 0.90; 8 % at most (user, 3.1.1)
DRAW_MARGIN_W = 1.5          # limit kept above the measured draw when jumping down to it
DRAW_JUMP_W = 3.0            # draw this far under the limit: the limit is not what holds the game
DRAW_BINDING_W = 1.2         # draw this close to the limit: the limit is what holds the game
FAST_SHORT_RATIO = 0.92      # last 3 s under this share of the cap ...
FAST_GAP_S = 3.0             # ... raise, at most once per this many seconds
STEP_UP_W = 2.0
SEVERE_RATIO = 0.85
SEVERE_STEP_W = 3.0
FLOOR_BACKOFF_S = 300.0      # a level that failed is not tried again for this long ...
FLOOR_BACKOFF_MAX_S = 1800.0  # ... doubling on each repeat up to this
# Periodic search is separate from the proven initial acquisition / floor policy.
SEARCH_BACKOFF = {"battery": (8.0, 180.0), "autopilot": (10.0, 240.0)}
SEARCH_COVERAGE = 0.8

def search_backoff(objective: str, repeats: int) -> float:
    base, maximum = SEARCH_BACKOFF.get(objective, (FLOOR_BACKOFF_S, FLOOR_BACKOFF_MAX_S))
    return min(maximum, base * 2 ** min(8, max(0, repeats - 1)))

PACE_MIN = 0.99              # the pilot locks points at the same pace
COVERAGE = 0.6               # share of a window's seconds with a real-frame reading
BALANCED_MARGIN_W = 1.0
MIN_TDP_W = 4.0
HOT_C = 85.0   # Deck health (user, 3.1.0): SteamOS lets the APU sit at 85-89 C, GFG does not
COOL_C = 80.0
COOL_S = 30.0
CRITICAL_C = 97.0
# Plugging or unplugging the charger makes SteamOS put its own TDP for that power source back.
# That is not the player moving the slider: an outside change this close to a charger change is
# taken over again (its value becomes the new ceiling) instead of pausing the Governor.
AC_GRACE_S = 15.0
# Autopilot (Deck report 3.0.7: 18 W, x3.75, 80+ C): never above 15 W, even when SteamOS's TDP
# was higher at the start (Steam's limit off). From 80 C it is "warm": the pilot does not climb
# above its point (no watts for a higher one) until 30 s under 75 C.
AUTOPILOT_MAX_W = 15.0   # every objective (user, 3.0.10): never above 15 W; the dock is the exception
# Deck health (user, 3.1.0): from 80 C no mode climbs to a more demanding point; from 90 C the
# TDP ceiling comes down a watt per window (HOT_C, 85 C), from 97 C the TDP drops to the minimum (CRITICAL_C).
WARM_C = {"autopilot": 80.0, "battery": 80.0, "balanced": 80.0, "quality": 80.0}
WARM_DOCK_C = 80.0
WARM_COOL_C = 75.0
EXTERNAL_WAIT_S = 10.0       # an outside change waits this long for the charger to show up
OBJECTIVES = ("battery", "balanced", "quality", "autopilot")
# User rule (3.0.9): down the TDP boldly, up reluctantly and with checks. A window that holds
# steps down 2 W every time (not only before the first failure); a shortfall raises only when a
# second window confirms it, by 1 W; a collapse gets 2 W, not the ceiling. Going back to the level
# a failed step down came from is not a raise: that level was checked already.
BOLD = ("autopilot", "battery", "balanced", "quality")   # every objective (user, 3.0.10): down boldly, up slowly
BOLD_UP_W = 1.0
# Stable point (GFG principle "find, lock, guard"): a level held for six windows in a row with a
# failed step just below it (or at the minimum) is locked: no more probing down, so no periodic
# dips from re-probes. A failed window unlocks it (the guard), and so does a lighter scene: the
# APU drawing 3 W under the limit for three windows in a row. Remembered per game, so the next
# launch starts at the point and TDP that were stable.
STABLE_WINDOWS = 6
STABLE_FLOOR_W = 2.5
LIGHTER_WINDOWS = 3
CONFIRM_WINDOWS = 2


def healthy(window: List[Dict[str, Any]], cap: int, temp_ok: bool, hold: float = 0.97,
            median: bool = False, pace_min: float = 0.0) -> Dict[str, Any]:
    """Verdict for one window of 1 s samples, with the reason a failed window failed. A missing
    pace is allowed (no generation running); a non-finite reading is broken telemetry."""
    n = len(window)
    if any(isinstance(s.get(k), float) and not math.isfinite(s[k]) for s in window for k in ("real", "pace")):
        return {"ok": None, "reason": "incomplete-telemetry"}
    reals = [s["real"] for s in window if s.get("real") is not None]
    if n == 0 or cap <= 0 or len(reals) < max(1, COVERAGE * n):
        return {"ok": None, "reason": "no-data"}
    real = statistics.median(reals) if median else sum(reals) / len(reals)
    paces = [s["pace"] for s in window if s.get("pace") is not None]
    pace = sum(paces) / len(paces) if paces else None
    over = sum(s.get("over_budget") or 0.0 for s in window) / n
    miss = sum(s.get("ring_miss") or 0.0 for s in window)
    p5 = sorted(reals)[int(0.05 * len(reals))]
    out = {"real": round(real, 2), "low": round(min(reals), 2), "p5": round(p5, 2), "pace": None if pace is None else round(pace, 4),
           "over_budget": round(over, 2), "ring_miss": miss}
    if real < hold * cap:
        return {**out, "ok": False, "reason": "below-cap"}
    if pace is not None and pace < (pace_min or PACE_MIN):
        return {**out, "ok": False, "reason": "pace"}
    if over >= 1.0:
        return {**out, "ok": False, "reason": "gpu-budget"}
    if miss > 0:
        return {**out, "ok": False, "reason": "ring-miss"}
    if not temp_ok:
        return {**out, "ok": False, "reason": "thermal"}
    required = [s for s in window if s.get("pace_required")]
    if required and sum(s.get("pace") is not None for s in required) < max(1, COVERAGE * len(required)):
        # Incomplete display evidence is not a failed power point, either.
        # Keep the existing level; native-FPS/thermal guards still apply.
        return {**out, "ok": None, "reason": "incomplete-pace"}
    return {**out, "ok": True, "reason": "holds"}


class PowerGovernor:
    def __init__(self, actuator: Any, model: Any, clock: Callable[[], float] = time.monotonic,
                 journal: Optional[Callable[..., None]] = None, experimental_hpcg: bool = False, startup_guard: bool = False, response_guard: bool = False, recovery_guard: bool = False, kng=None) -> None:
        self.kng = kng if not experimental_hpcg else None
        self.experimental_hpcg = bool(experimental_hpcg)
        self.startup_guard = bool(startup_guard and not self.experimental_hpcg)
        self.response_guard = bool(response_guard and not self.experimental_hpcg)
        self.recovery_guard = bool(recovery_guard and not self.experimental_hpcg)
        self._launch_id = None
        self._launch_ready = False
        self.actuator = actuator
        self.model = model
        self.clock = clock
        self.journal = journal
        self.enabled = True
        self._act_cache: Optional[Tuple[float, Dict[str, Any]]] = None
        self.restore_pending = False
        self.ac: Optional[bool] = None
        self.ac_changed_at = -1e9
        self._reset_session()

    def _reset_session(self) -> None:
        self.flux = Flux()
        self._kng_candidate=False
        if self.kng:self.kng.reset()
        self.key: Optional[str] = None
        self.objective = "balanced"
        self.owned = False
        self.paused = ""  # reason the Governor stopped for this session
        self.external_at: Optional[float] = None  # an outside TDP change seen, not yet explained
        self.tdp: Optional[float] = None
        self.ceiling: Optional[float] = None
        self.player_ceiling: Optional[float] = None   # SteamOS's TDP when the Governor took over
        self.thermal_ceiling: Optional[float] = None
        self.cool_since: Optional[float] = None
        self.warm = False                             # from 80 C: no climbing to a higher point
        self.dock = False                             # an external display: warm hold in every mode


        self.start_hint: Optional[float] = None       # the game list's start TDP (light 7 W, heavy 15 W)
        self.warm_cool_since: Optional[float] = None
        # cap -> (TDP that failed, until, repeats): no probe at or below that TDP until then
        self.floors: Dict[int, Tuple[float, float, int]] = {}
        self.last_good: Dict[int, float] = {}   # cap -> lowest TDP that held a whole window
        self.lowest_ok: Optional[float] = None
        self.held_at_tdp = False                # a window held since the last TDP write
        self.dips = False                       # the last held window dipped under the p5 line
        self.search_probe = False
        self.search_restore_pending = False
        self.acquisition_restore: Optional[Tuple[float, str, int, float]] = None
        self.probe_bad = 0
        self.search_at: Dict[int, float] = {}
        self.search_failures: Dict[int, int] = {}
        self.probe_from: Optional[float] = None  # the level a step down came from (until it holds)
        self.hold = False
        self.window: List[Dict[str, Any]] = []
        self.window_start = 0.0
        self.recent: Deque[Optional[float]] = deque(maxlen=SUSTAIN_S)
        self.started: set = set()
        self.fast_at = -1e9
        self.changed_at = -1e9
        self.healthy_since: Optional[float] = None
        self.epoch: Any = -1
        self.cap = 0
        self.last: Dict[str, Any] = {}
        self.learned = False
        self.fast = True
        self.fail_streak = 0                    # failed windows in a row (bold: a raise needs 2)
        self.stable = False                     # the level is locked (no probing down)
        self.stable_cap = 0
        self.stable_tdp: Optional[float] = None
        self.same_windows = 0                   # held windows in a row at this TDP
        self.lighter_windows = 0                # held windows in a row with the draw far under the limit
        self._response_samples = deque(maxlen=4)
        self._response_context = None
        self._raise_trial = None
        self._raise_reported = False
        self._acquisition_uncertain = False
        self._startup_active = False
        self._startup_samples = deque(maxlen=6)
        self._startup_clean_at = None
        self._startup_clean_count = 0
        self._startup_context = None
        self._predictive_invalid = 0
        self._predictive_last_tick = None
        self._predictive_context = None

    @property
    def floor_fail(self) -> Dict[int, float]:
        """Active floors (cap -> the TDP that failed), for status and tests."""
        now = self.clock()
        return {c: f[0] for c, f in self.floors.items() if now < f[1]}

    def _note(self, kind: str, **fields: Any) -> None:
        if self.journal:
            try:
                self.journal(kind, **fields)
            except Exception:
                pass

    # ------------------------------------------------------------------ session
    def stop(self, reason: str = "session-end") -> Dict[str, Any]:
        result: Dict[str, Any] = {"restored": False}
        if self.owned:
            result = self._wrote(self.actuator.restore_if_owned())
            self._note("governor-restore", reason=reason, restored=result.get("restored"), error=result.get("error"))
        if result.get("success") is False or result.get("error"):
            # The player's TDP is still owed: retried every tick, no new claim until it is back.
            self.restore_pending = True
            self.window = []
            return result
        self.restore_pending = False
        self._reset_session()
        return result

    def _limits(self) -> Dict[str, Optional[float]]:
        st = self._act()
        low = max(MIN_TDP_W, float(st.get("minimum_tdp_w") or 0.0))
        return {"low": low, "ceiling": st.get("initial_tdp_w") or st.get("ceiling_tdp_w"), "draw": st.get("draw_w")}

    def _start(self, key: str, objective: str) -> None:
        claim = self._wrote(self.actuator.claim())
        if not claim.get("owned"):
            self.paused = claim.get("error") or "TDP control is not available"
            self._note("governor-unavailable", error=self.paused)
            return
        self.owned = True
        self.key = key
        self.objective = objective
        lim = self._limits()
        self.player_ceiling = float(lim["ceiling"] or 15.0)
        self.ceiling = self._ceiling_for(objective)
        self.tdp = self.player_ceiling
        if self.ceiling < self.tdp - 0.05:
            self._write(self.ceiling, "autopilot-ceiling")
        now = self.clock()
        failures = self.model.floor_failures(key) if self.model else {}
        for point, (tdp, age, n) in failures.items():
            if point.startswith("cap") and point[3:].isdigit():
                left = min(FLOOR_BACKOFF_MAX_S, FLOOR_BACKOFF_S * 2 ** min(3, max(1, n) - 1)) - age
                if left > 0:
                    self.floors[int(point[3:])] = (float(tdp), now + left, max(1, n))
        self._note("governor-start", key=key, objective=objective, ceiling_w=self.ceiling)

    def _top(self) -> float:
        """The highest TDP allowed now: the session ceiling, lowered by heat."""
        return min(x for x in (self.ceiling, self.thermal_ceiling) if x is not None)

    def _ceiling_for(self, objective: str) -> float:
        player = self.player_ceiling or 15.0
        if self.dock:
            # Dock (user, 3.1.0): a high TDP is fine on the TV, the temperature guards it. SteamOS
            # gives 20 W on the dock's power (Deck report 3.1.2): the Governor used to pull it back
            # to 15 W and the pilot then dropped to x2.4 "at full power".
            return player
        return min(player, AUTOPILOT_MAX_W)

    def _first_level(self, cap: int) -> None:
        """Classic initial point. Flux begins at the inherited or measured limit."""
        if self.flux.enabled:
            # Acquire from actual player power. No speculative boot-time cut.
            return
        if self._kng_candidate or self.experimental_hpcg or self.objective == "quality" or not self.ceiling:
            return
        learned = self.model.get(f"{self.key}|cap{cap}") if self.model else None
        if learned and learned.get("tdp_w"):
            target, why = float(learned["tdp_w"]) + 1.0, "warm-start"
        elif (self.key, self.objective) not in self.started:
            # A fresh game starts low; later unknown points keep the level the session reached.
            # The game list (user, 3.1.0): a light game starts at 7 W, a heavy one at the ceiling.
            if self.start_hint is not None:
                target, why = min(self.start_hint, self.ceiling), "start-level-game-class"
            else:
                target, why = START_W.get(self.objective, self.ceiling), "start-level"
        else:
            return
        self.started.add((self.key, self.objective))
        floor = self._floor(cap)
        target = max(target, floor) if floor else target
        if target < self.ceiling - 0.05 and (self.tdp is None or self.tdp > target + 0.05):
            if self._write(target, why):
                self.probe_from = self.ceiling

    def _floor(self, cap: int) -> float:
        """The lowest TDP a probe may try at this point (0 = none)."""
        now = self.clock()
        f = self.floors.get(cap)
        margin = 1.0 + BALANCED_MARGIN_W if self.objective == "balanced" else 1.0
        hard = f[0] + margin if f and now < f[1] else 0.0
        return hard

    def _failed(self, cap: int, tdp: float, *, persist: bool = True) -> None:
        """A step to ``tdp`` did not hold: a floor that expires, longer when it repeats."""
        prev = self.floors.get(cap)
        n = prev[2] + 1 if prev and abs(prev[0] - tdp) < 0.55 else 1
        backoff = min(FLOOR_BACKOFF_MAX_S, FLOOR_BACKOFF_S * 2 ** min(3, n - 1))
        self.floors[cap] = (tdp, self.clock() + backoff, n)
        if self.model and persist:
            self.model.record_floor_failure(self.key, f"cap{cap}", tdp, count=n)
        self._note("governor-floor", cap=cap, tdp=tdp, repeats=n, backoff_s=backoff)

    def _write(self, watts: float, why: str, *, force: bool = False) -> bool:
        lim = self._limits()
        ceiling = self._top()
        target = round(max(lim["low"] or MIN_TDP_W, min(ceiling, watts)), 1)
        if not force and self.tdp is not None and abs(target - self.tdp) < 0.05:
            return False
        result = self._wrote(self.actuator.set_tdp_w(target))
        if not result.get("success"):
            state = result.get("state") or {}
            if state.get("external_change"):
                self.owned = False
                self.external_at = self.clock() if self.external_at is None else self.external_at
            else:
                self._note("governor-write-failed", watts=target, error=result.get("error"))
            return False
        self._note("governor-tdp", watts=target, was=self.tdp, why=why)
        observed = (result.get("state") or {}).get("observed_tdp_w")
        self.tdp = float(observed) if isinstance(observed, (int, float)) and math.isfinite(observed) and observed > 0 else target
        self.held_at_tdp = False
        self.changed_at = self.clock()
        self.window = []
        return True

    def _external(self, now: float) -> bool:
        """An outside TDP change: SteamOS's own after a charger change (take over again, its
        value is the new ceiling), else the player's (pause for this game). True while waiting."""
        observed = self._act().get("observed_tdp_w")
        steamos = (isinstance(observed, (int, float)) and self.player_ceiling is not None
                   and abs(observed - self.player_ceiling) < 0.55)
        if now - self.ac_changed_at <= AC_GRACE_S or steamos:
            # A charger change, or SteamOS putting its own TDP back (after sleep or a game start:
            # the very value it had when the Governor took over), not the player's slider.
            was = self.tdp
            self.external_at = None
            claim = self._wrote(self.actuator.claim())
            if not claim.get("owned"):
                self._pause(claim.get("error") or "TDP control is not available")
                return True
            self.owned = True
            self.player_ceiling = float(self._limits()["ceiling"] or self.player_ceiling or 15.0)
            self.ceiling = self._ceiling_for(self.objective)
            self.tdp = self.player_ceiling
            self._note("governor-reclaimed", reason="steamos-restore" if steamos else "power-source", ac=self.ac,
                       ceiling_w=self.ceiling, was=was)
            if was is not None and was < self.ceiling - 0.05 and self.objective != "quality":
                self._write(was, "power-source")   # keep the level the session had reached
            elif self.ceiling < self.tdp - 0.05:
                self._write(self.ceiling, "autopilot-ceiling")
            self.window, self.window_start = [], now
            return False
        if now - self.external_at < EXTERNAL_WAIT_S:
            return True
        self.external_at = None
        self._pause("TDP changed outside GFG Extreme (Steam's slider?): the Governor stays off for this game")
        return True

    def _pause(self, reason: str) -> None:
        self.paused = reason
        self.owned = False
        self._note("governor-paused", reason=reason)

    # ------------------------------------------------------------------ tick
    def tick(self, sample: Dict[str, Any]) -> Dict[str, Any]:
        """One second. sample: key (game|refresh|objective), objective, cap (the locked point,
        0 = none), hold_ceiling, epoch, real, pace, over_budget, ring_miss (per second), temp_c,
        draw_w, experiment (Power Split / GPU clock trying a step), game (bool)."""
        now = self.clock()
        ac = sample.get("ac")
        if isinstance(ac, bool):
            if self.ac is not None and ac != self.ac:
                self.ac_changed_at = now
                self._note("governor-power-source", ac=ac)
            self.ac = ac
        if self.restore_pending:
            self.stop("retry-restore")
            if self.restore_pending:
                return self.status()
        if not self.enabled or not sample.get("game"):
            if self.owned or self.key:
                self.stop("no-game" if self.enabled else "disabled")
            return self.status()
        key = str(sample.get("key") or "")
        objective = sample.get("objective") if sample.get("objective") in OBJECTIVES else "balanced"
        self.dock = bool(sample.get("dock"))


        hint = sample.get("start_w")
        self.start_hint = float(hint) if isinstance(hint, (int, float)) and hint > 0 else None
        if key != self.key:
            if self.owned:
                self.stop("context-change")
                if self.restore_pending:
                    return self.status()
            self._reset_session()
            self.key = key
            # The reset clears the session's dock flag: the ceiling taken at the start needs it.
            self.dock = bool(sample.get("dock"))


            self.start_hint = float(hint) if isinstance(hint,(int,float)) and hint>0 else None
            if self.enabled:
                self._start(key, objective)
            self.window_start = now
        temp = sample.get("temp_c")
        # Choose a single controller for this session. Old runtimes retain
        # their previous policy until ownership ends, including on updates.
        if sample.get("flux") and self.flux.mode is None and not self.started and not self.search_probe:
            self.flux.enabled = True
        if self.flux.prepare(self, sample, now, temp, objective, HOT_C):
            return self.status()
        if not self.flux.enabled and self.kng and self.kng.prepare(self,sample,now,temp,objective):
            return self.status()
        if (self.search_probe or self.acquisition_restore is not None or (self.experimental_hpcg and self.probe_from is not None)) and temp is not None and temp >= HOT_C:
            # Never let a profile transition or a retry raise a hot APU.
            if self.tdp is not None:
                self.thermal_ceiling = min(self._top(), self.tdp)
            if self.search_probe:
                self._cancel_search(now, "thermal")
            self.acquisition_restore = None
            self.probe_from = None
            if self.owned and self._thermal(now, temp):
                return self.status()
        if self.acquisition_restore is not None and self.owned:
            self._retry_acquisition_restore()
            return self.status()
        if self.experimental_hpcg and self.owned and self.probe_from is not None and not self.search_probe:
            # Abort a lowered, unconfirmed point before changing policy; never overwrite
            # an external control or a hot limit. Existing recovery keeps ownership journal.
            if self._verified().get("external_change"):
                self.tdp = self.probe_from
                self.probe_from = None
                self.owned = False
                self.external_at = now
            elif objective != self.objective and (temp is None or temp < HOT_C):
                self._restore_acquisition(self.probe_from, "predictive-objective-change")
                return self.status()
        if objective != self.objective and self.owned:
            if self.search_probe and not self._finish_search(now, False):
                return self.status()
            self.search_at.clear()
            self.search_failures.clear()
            self.objective = objective
            self._unlock("objective-changed")
            self.ceiling = self._ceiling_for(objective)
            if self.tdp is not None and self.tdp > self.ceiling + 0.05:
                self._write(self.ceiling, "autopilot-ceiling")
            if objective not in WARM_C and not self.dock:
                self.warm, self.warm_cool_since = False, None
            self.window = []
            self.window_start = now
            self.recent.clear()
            self.probe_from = None
            if objective == "quality":
                self._write(self.ceiling or 15.0, "quality")
            elif self.cap > 0:
                self._first_level(self.cap)
        if self.external_at is None and self.owned and self._verified().get("external_change"):
            if self.kng and self.kng.active:self.kng.external(self)
            if self.search_probe:
                previous = self.probe_from
                self._cancel_search(now, "external-change")
                # If SteamOS reclaims the control, resume the verified point,
                # never the abandoned experimental limit.
                if previous is not None:
                    self.tdp = previous
            self.owned = False
            self.external_at = now
        if self.external_at is not None and not self.paused:
            if self._external(now):
                return self.status()
        if self.paused or not self.owned:
            return self.status()

        if self._thermal(now, temp):
            return self.status()
        if self.experimental_hpcg:
            sig = (sample.get("epoch"), sample.get("cap"), objective, sample.get("predictive_context"), ac, self.dock)
            jump = self._predictive_last_tick is not None and not 0 <= now - self._predictive_last_tick <= 10
            changed = self._predictive_context is not None and sig != self._predictive_context
            self._predictive_last_tick, self._predictive_context = now, sig
            if jump or changed or sample.get("hold_ceiling"):
                self.window, self.window_start = [], now
                self.recent.clear()
                self.healthy_since = None
                self._predictive_invalid = 0
                self._unlock("predictive-context")
                if self.probe_from is not None and (temp is None or temp < HOT_C):
                    if self.search_probe:
                        self._finish_search(now, False)
                    else:
                        self._restore_acquisition(self.probe_from, "predictive-context-rollback")
                    return self.status()
        if self.flux.enabled:
            self.flux.promotion_step(self, sample, now)
        if sample.get("hold_ceiling"):
            if self.response_guard:
                self._response_clear()
            if self.startup_guard:
                self._startup_clear()
            if self.search_probe and not self._finish_search(now, False):
                return self.status()
            self.hold = True
            self._write(self.ceiling or 15.0, "pilot-measures")
            self.window, self.window_start, self.healthy_since = [], now, None
            self.recent.clear()
            self.probe_from = None
            return self.status()
        self.hold = False
        cap = int(sample.get("cap") or 0)
        if sample.get("epoch") != self.epoch or cap != self.cap:
            if self.search_probe and not self._finish_search(now, False):
                return self.status()
            first = cap > 0 and cap != self.cap
            self.epoch = sample.get("epoch")
            self.cap = cap
            self.window = []
            self.window_start = now
            self.healthy_since = None
            self.recent.clear()
            self.fail_streak = 0
            if first and self.stable and cap == self.stable_cap and self.stable_tdp is not None:
                # Back from a pilot trial to the locked point: straight to its locked level.
                self._write(self.stable_tdp, "stable-point")
            elif first:
                self._unlock("point-changed")   # a new policy epoch alone (Power Split) keeps the lock
                self.learned = False
                self._first_level(cap)
        if self.cap <= 0:
            if self.response_guard:
                self._response_clear()
            if self.startup_guard:
                self._startup_clear()
            self.window = []
            self.window_start = now
            self.last = {"ok": None, "reason": "no-cap"}
            return self.status()
        if self.flux.enabled and self.objective != "quality":
            self.flux.tick(self, sample, now, temp)
            return self.status()
        if not self.flux.enabled and self.kng and self.kng.tick(self,sample,now,temp):
            return self.status()
        if self.experimental_hpcg and self.probe_from is not None and not self.search_probe:
            from .governor_predictive import number
            real, pace = number(sample.get("real")), number(sample.get("pace"))
            valid = real is not None and (not sample.get("pace_required") or pace is not None) and sample.get("predictive_fresh", True)
            self._predictive_invalid = 0 if valid else self._predictive_invalid + 1
            bad = valid and (real < SHORT_RATIO.get(self.objective, FAST_SHORT_RATIO) * self.cap or (pace is not None and pace < PACE_RATIO.get(self.objective, PACE_MIN)) or (sample.get("over_budget") or 0) >= 1 or (sample.get("ring_miss") or 0) > 0)
            severe = valid and (real < SEVERE_RATIO * self.cap or (pace is not None and pace < SEVERE_RATIO))
            self.probe_bad = self.probe_bad + 1 if bad else 0
            if now > self.changed_at and (severe or self.probe_bad >= 2 or self._predictive_invalid >= 3 or now - self.changed_at >= 14):
                self._restore_acquisition(self.probe_from, "predictive-probe-rollback")
                self.probe_bad = self._predictive_invalid = 0
                return self.status()
        real = sample.get("real")
        self.recent.append(None if real is None else float(real))
        if self.response_guard:
            self._response_observe(now, sample)
        if self.startup_guard:
            self._startup_observe(now, sample)
        if self.search_probe:
            if self._search_guard(now, sample):
                return self.status()
            if now - self.changed_at >= (14 if self.experimental_hpcg else 2 * WINDOW_S):
                self._finish_search(now, False)
                return self.status()
        elif self.experimental_hpcg and self._predictive_recover(now, sample, temp):
            return self.status()
        elif self._fast_guard(now, sample):
            return self.status()
        if now - self.changed_at < SETTLE_S:
            self.window_start = now
            return self.status()
        self.window.append(sample)
        if now - self.window_start < (FAST_WINDOW_S if self.fast else WINDOW_S):
            return self.status()
        temp_ok = temp is None or temp < HOT_C
        verdict = healthy(self.window, self.cap, temp_ok, HOLD_RATIO.get(self.objective, 0.97),
                          pace_min=PACE_RATIO.get(self.objective, PACE_MIN),
                          median=self.objective == "autopilot")
        if len(self.window) < COVERAGE * (now - self.window_start):
            verdict = {"ok": None, "reason": "no-data"}   # missed ticks: too few seconds were seen
        draws = [s["draw_w"] for s in self.window if isinstance(s.get("draw_w"), (int, float))]
        verdict["draw"] = round(statistics.median(draws), 2) if draws else None
        if self.objective in SEARCH_BACKOFF:
            # Search is more conservative than the ordinary acquisition window.
            # Do not accept sparse telemetry or a stale PACE estimate as proof.
            count = len(self.window)
            valid_real = sum(isinstance(x.get("real"), (int, float)) and math.isfinite(x["real"]) for x in self.window)
            required = [x for x in self.window if x.get("pace_required")]
            valid_pace = sum(isinstance(x.get("pace"), (int, float)) and math.isfinite(x["pace"]) for x in required)
            verdict["search_coverage"] = (count >= SEARCH_COVERAGE * (now - self.window_start)
                                          and valid_real >= SEARCH_COVERAGE * count
                                          and valid_pace >= SEARCH_COVERAGE * len(required))
        if self.experimental_hpcg:
            from .governor_predictive import choose_descent, verified_draws
            duration = now-self.window_start
            evidence = verified_draws(self.window, cap=self.cap, current=self.tdp, duration=duration) if self.tdp is not None else None
            verdict["predictive_evidence"] = evidence is not None
            verdict["predictive_target"] = choose_descent(self.window, cap=self.cap, objective=self.objective,
                current=self.tdp, floor=self._floor(self.cap) or self._limits()["low"] or MIN_TDP_W,
                duration=duration) if evidence is not None else None
        self.window = []
        self.window_start = now
        self.last = verdict
        self._decide(now, verdict, temp)
        return self.status()

    def _stable_check(self, draw: Any) -> bool:
        """True while the level is locked (no step down this window)."""
        lighter = isinstance(draw, (int, float)) and self.tdp is not None and self.tdp - draw >= DRAW_JUMP_W
        if self.stable:
            self.lighter_windows = self.lighter_windows + 1 if lighter else 0
            if self.lighter_windows < LIGHTER_WINDOWS:
                return True
            self._unlock("lighter-scene")
            return False
        f = self.floors.get(self.cap)
        low = self._limits()["low"] or MIN_TDP_W
        below = (f is not None and self.tdp is not None and f[0] >= self.tdp - STABLE_FLOOR_W) or (
            self.tdp is not None and self.tdp <= low + 0.05)
        if self.same_windows >= STABLE_WINDOWS and below and not lighter:
            self.stable = True
            self.stable_cap, self.stable_tdp = self.cap, self.tdp
            self.lighter_windows = 0
            self._note("governor-stable", cap=self.cap, tdp_w=self.tdp)
            if self.model and self.key:
                self.model.record(f"{self.key}|stable", str(self.cap), self.tdp)
            return True
        return False

    def _unlock(self, why: str) -> None:
        if self.stable:
            self._note("governor-unlocked", reason=why, cap=self.cap, tdp_w=self.tdp)
        self.stable = False
        self.stable_cap, self.stable_tdp = 0, None
        self.same_windows = 0
        self.lighter_windows = 0

    def _thermal(self, now: float, temp: Optional[float]) -> bool:
        """True when the temperature decided this second."""
        if temp is None:
            self.cool_since = None
            return False
        if temp >= CRITICAL_C:
            self.thermal_ceiling = self._limits()["low"]
            self.cool_since = None
            self._write(self.thermal_ceiling or MIN_TDP_W, "critical-temperature")
            return True
        warm = WARM_C.get(self.objective, WARM_DOCK_C if self.dock else None)
        if warm is not None:
            if temp >= warm:
                self.warm_cool_since = None
                if not self.warm:
                    self.warm = True
                    self._note("governor-warm", temp_c=temp, tdp_w=self.tdp)
            elif self.warm and temp < WARM_COOL_C:
                if self.warm_cool_since is None:
                    self.warm_cool_since = now
                elif now - self.warm_cool_since >= COOL_S:
                    self.warm, self.warm_cool_since = False, None
                    self._note("governor-cooled", temp_c=temp, warm=True)
            elif temp >= WARM_COOL_C:
                self.warm_cool_since = None
        if temp < COOL_C and self.thermal_ceiling is not None:
            if self.cool_since is None:
                self.cool_since = now
            elif now - self.cool_since >= COOL_S:
                self.thermal_ceiling = None
                self.cool_since = None
                self._note("governor-cooled", temp_c=temp)
                if self.objective == "quality":
                    self._write(self.ceiling or 15.0, "cooled")
        elif temp >= COOL_C:
            self.cool_since = None
        return False

    def _binding(self, draw: Any) -> bool:
        """The limit is what holds the game: the draw sits at it (unknown draw counts as yes)."""
        if not isinstance(draw, (int, float)) or self.tdp is None:
            return True
        return float(draw) >= self.tdp - DRAW_BINDING_W

    def _cancel_search(self, now: float, reason: str) -> None:
        """Thermal and ownership safety take precedence; never restore over either."""
        self.search_at[self.cap] = now + search_backoff(self.objective, 1)
        self.search_probe = False
        self.search_restore_pending = False
        self.probe_from = None
        self.probe_bad = 0
        self.window, self.window_start = [], now
        self.recent.clear()
        self._unlock(reason)
        self._note("governor-search-cancelled", reason=reason, cap=self.cap)

    def _finish_search(self, now: float, success: bool) -> bool:
        if not self.search_probe or self.probe_from is None:
            return True
        if not success or self.search_restore_pending:
            self.search_restore_pending = True
            target = min(self.probe_from, self._top())
            if not self._write(target, "search-rollback", force=True):
                if not self.owned and self.external_at is not None:
                    previous = self.probe_from
                    self._cancel_search(now, "external-change")
                    if previous is not None:
                        self.tdp = previous
                elif self.owned and self._act().get("owned") is False:
                    # An unverified actuator write can drop its internal ownership.
                    # Its recovery journal still owes the original player limits.
                    result = self._wrote(self.actuator.restore_if_owned())
                    if result.get("success") is False or result.get("error"):
                        self.restore_pending = True
                    else:
                        self._cancel_search(now, "actuator-recovery")
                        self._pause("TDP rollback could not be verified; player limits restored if owned")
                return False
            n = self.search_failures.get(self.cap, 0) + 1
            self.search_failures[self.cap] = n
            self.search_at[self.cap] = now + search_backoff(self.objective, n)
            self.fast_at = now
            self.healthy_since = None
            self.recent.clear()
            self.window, self.window_start = [], now
            self._note("governor-search-rejected", cap=self.cap, retry_s=search_backoff(self.objective, n))
        else:
            self.search_failures.pop(self.cap, None)
            self.search_at[self.cap] = now + search_backoff(self.objective, 1)
            self.floors.pop(self.cap, None)
            if self.model and self.key:
                self.model.record_floor_failure(self.key, f"cap{self.cap}", None)
            self.stable = True
            self.stable_cap, self.stable_tdp = self.cap, self.tdp
            self.last_good[self.cap] = min(self.last_good.get(self.cap, self.tdp), self.tdp)
            self.lowest_ok = self.tdp if self.lowest_ok is None else min(self.lowest_ok, self.tdp)
            self.held_at_tdp = True
            self.healthy_since = now
            self.learned = False
            if self.model and self.key:
                self.model.record(f"{self.key}|stable", str(self.cap), self.tdp)
            self._note("governor-search-accepted", cap=self.cap, tdp_w=self.tdp)
        self.search_probe = False
        self.search_restore_pending = False
        self.probe_from = None
        self.probe_bad = 0
        return True

    def _search_guard(self, now: float, sample: Dict[str, Any]) -> bool:
        """Fast rollback only for a periodic experiment, never normal acquisition."""
        if not self.search_probe or self.probe_from is None:
            return False
        if self.search_restore_pending:
            self._finish_search(now, False)
            return True
        real, pace = sample.get("real"), sample.get("pace")
        vr = isinstance(real, (int, float)) and math.isfinite(real)
        vp = isinstance(pace, (int, float)) and math.isfinite(pace)
        bad = ((vr and real < SHORT_RATIO.get(self.objective, FAST_SHORT_RATIO) * self.cap)
               or (vp and pace < PACE_RATIO.get(self.objective, PACE_MIN))
               or (sample.get("over_budget") or 0) >= 1
               or (sample.get("ring_miss") or 0) > 0)
        self.probe_bad = self.probe_bad + 1 if bad else 0
        severe = ((vr and real < SEVERE_RATIO * self.cap) or (vp and pace < SEVERE_RATIO))
        if severe or self.probe_bad >= 2:
            self._finish_search(now, False)
            return True
        return False

    def _maybe_search(self, now: float, draw: Any, verdict: Optional[Dict[str, Any]] = None) -> None:
        """One watt below a known good point. Never relax the original guards."""
        if not self.stable or self.objective not in SEARCH_BACKOFF or self.tdp is None or self.probe_from is not None:
            return
        if self.cap <= 0 or self.warm or self.thermal_ceiling is not None:
            return
        if verdict is None or not self._search_healthy(verdict):
            return
        if self.experimental_hpcg:
            if verdict.get("predictive_evidence") is not True:
                return
            if self._floor(self.cap) >= self.tdp - .95 and (not isinstance(draw, (int, float)) or self.tdp - draw < 1.8):
                return
        low = self._limits()["low"] or MIN_TDP_W
        if self.tdp - STEP_DOWN_W < low - .05:
            return
        due = self.search_at.setdefault(self.cap, now + search_backoff(self.objective, 1))
        if now < due:
            return
        previous = self.tdp
        if self._write(previous - STEP_DOWN_W, "adaptive-search"):
            if self.tdp >= previous - .45:
                self.search_at[self.cap] = now + search_backoff(self.objective, 1)
                return
            self.search_probe = True
            self.search_restore_pending = False
            self.probe_from = previous
            self.probe_bad = 0
            self.recent.clear()
            self.window_start = now
        elif self.owned:
            # Even a failed write may have changed one PPT limit. The actuator
            # journal identifies our changes; restore the known point before
            # any further search or learning.
            self.search_probe = True
            self.probe_from = previous
            self.search_restore_pending = True
            self._finish_search(now, False)
        else:
            self.search_at[self.cap] = now + search_backoff(self.objective, 1)

    def _search_healthy(self, verdict: Dict[str, Any]) -> bool:
        pace = verdict.get("pace")
        return bool(verdict.get("ok") is True
                    and verdict.get("search_coverage") is True
                    and verdict.get("real", 0) >= .985 * self.cap
                    and verdict.get("p5", 0) >= .97 * self.cap
                    and (pace is None or pace >= .99)
                    and (verdict.get("over_budget") or 0) == 0
                    and (verdict.get("ring_miss") or 0) == 0)

    def _restore_acquisition(self, target: float, reason: str) -> None:
        """A rejected initial probe remains rejected until its rollback is verified."""
        assert self.tdp is not None
        self.acquisition_restore = (target, reason, self.cap, self.tdp)
        self._acquisition_uncertain = self.response_guard and self._probe_nonbinding()
        self._retry_acquisition_restore()

    def _retry_acquisition_restore(self) -> None:
        pending = self.acquisition_restore
        if pending is None:
            return
        target, reason, cap, failed = pending
        if self._write(target, reason, force=True):
            if self._acquisition_uncertain:
                # Preserve the exact in-session floor, repeat count, cooldown
                # and stable-point contract. Only omit durable failure learning.
                self._failed(cap, failed, persist=False)
                self._note("governor-probe-inconclusive", cap=cap, tdp_w=failed,
                           retry_s=max(0.0, self.floors[cap][1]-self.clock()))
            else:
                self._failed(cap, failed)
            self._acquisition_uncertain = False
            self.acquisition_restore = None
            self.probe_from = None
            self.recent.clear()
            self.window = []
            self.window_start = self.clock()
            return
        if not self.owned and self.external_at is not None:
            # External controls win. A subsequent SteamOS reclaim can use
            # the last good level instead of the abandoned lower limit.
            self.tdp = min(target, self._top())
            self.acquisition_restore = None
            self.probe_from = None
        elif self.owned and self._act().get("owned") is False:
            result = self._wrote(self.actuator.restore_if_owned())
            if result.get("success") is False or result.get("error"):
                self.restore_pending = True
            else:
                self.acquisition_restore = None
                self.probe_from = None
                self._unlock("actuator-recovery")
                self._pause("TDP rollback could not be verified; player limits restored if owned")

    def _predictive_recover(self, now: float, sample: Dict[str, Any], temp: Optional[float]) -> bool:
        """Bounded early recovery for a confirmed, power-bound native-FPS deficit."""
        from .governor_predictive import number
        if (self.probe_from is not None or self.tdp is None or self.ceiling is None
                or self.cap <= 0 or temp is None or temp >= HOT_C
                or now-self.changed_at < SETTLE_S or now-self.fast_at < FAST_GAP_S
                or not sample.get("predictive_fresh", True)):
            return False
        draw = number(sample.get("draw_w"))
        if draw is None or not self._binding(draw) or self.tdp >= self._top()-.05:
            return False
        recent = list(self.recent)
        severe = len(recent) >= 2 and all(number(v) is not None and v < SEVERE_RATIO*self.cap for v in recent[-2:])
        short = len(recent) >= 3 and all(number(v) is not None and v < SHORT_RATIO.get(self.objective, FAST_SHORT_RATIO)*self.cap for v in recent[-3:])
        if not severe and not short:
            return False
        previous = self.tdp
        self.fast = False
        self.fast_at = now
        self.healthy_since = None
        self.recent.clear()
        self._unlock("predictive-load-recovery")
        if not self._write(previous + (2 if severe else 1), "predictive-load-recovery") and self.owned:
            self._restore_acquisition(previous, "predictive-recovery-write-failed")
        return True

    def _response_clear(self) -> None:
        self._response_samples.clear()
        self._response_context = None
        self._raise_trial = None
        self._raise_reported = False

    def _response_observe(self, now: float, sample: Dict[str, Any]) -> None:
        """Small, fresh sample history; do not infer an IO stall from missing data."""
        q = self._response_samples
        context = (self.key, self.epoch, self.cap, self.objective, self.ac, self.dock,
                   self.tdp, self.changed_at)
        if context != self._response_context:
            q.clear()
            self._response_context = context
        trial = self._raise_trial
        if trial and (trial[0] != context or not 0 <= now - trial[1] < 12.0):
            self._raise_trial = None
            self._raise_reported = False
        if q and not .5 <= now - q[-1][0] <= 2.5:
            q.clear()
            self._raise_trial = None
            self._raise_reported = False
        real, pace, draw = sample.get("real"), sample.get("pace"), sample.get("draw_w")
        def finite(v):
            return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        if (not sample.get("response_fresh", True) or not finite(real) or real < 0
                or not finite(draw) or draw <= 0 or self.tdp is None
                or (sample.get("pace_required") and not finite(pace))):
            q.clear()
            return
        q.append((now, real, pace if finite(pace) else None, draw))

    def _probe_nonbinding(self) -> bool:
        # A rollback and its complete session-local backoff stay mandatory.
        # Two clearly nonbinding post-step samples are grounds to omit only
        # the persistent failure record. Unknown draw keeps legacy policy.
        q = list(self._response_samples)[-2:]
        return (self.tdp is not None and len(q) == 2 and q[-1][0] - q[0][0] >= .8
                and all(t > self.changed_at and draw <= self.tdp - 1.8
                        for t, _, _, draw in q))

    def _response_allow_raise(self, now: float) -> bool:
        """A bounded hold of a SECOND unsolicited increase, never a rollback."""
        trial = self._raise_trial
        if not self.response_guard or self.objective == "quality" or not trial:
            return True
        ctx, started, old_real, old_pace = trial
        if ctx != self._response_context or not 0 <= now - started < 12.0:
            return True
        q = list(self._response_samples)[-3:]
        if (len(q) < 3 or q[-1][0] - q[0][0] < 1.6
                or self.tdp is None or any(t < started + 2.0 or draw > self.tdp - 1.8
                                            for t, _, _, draw in q)):
            return True
        current_real = statistics.median(row[1] for row in q)
        paces = [row[2] for row in q if row[2] is not None]
        current_pace = statistics.median(paces) if len(paces) == len(q) else None
        fps_gain = current_real - old_real >= max(.75, .03 * self.cap)
        pace_gain = old_pace is not None and current_pace is not None and current_pace - old_pace >= .025
        if fps_gain or pace_gain:
            return True
        if not self._raise_reported:
            self._note("governor-raise-no-response", cap=self.cap, tdp_w=self.tdp,
                       before_fps=old_real, after_fps=current_real,
                       retry_s=round(12.0 - (now-started), 1))
            self._raise_reported = True
        return False

    def _response_write_raise(self, now: float, target: float, reason: str) -> bool:
        old = self.tdp
        rows = list(self._response_samples)[-3:] if self.response_guard else []
        if not self._write(target, reason):
            return False
        self._raise_trial = None
        self._raise_reported = False
        if (self.response_guard and old is not None and self.tdp is not None
                and self.tdp > old + .45 and self.objective != "quality"
                and len(rows) >= 2 and rows[-1][0] - rows[0][0] >= .8):
            pace = [row[2] for row in rows if row[2] is not None]
            ctx = (self.key, self.epoch, self.cap, self.objective, self.ac, self.dock,
                   self.tdp, self.changed_at)
            self._raise_trial = (ctx, now, statistics.median(row[1] for row in rows),
                                 statistics.median(pace) if len(pace) == len(rows) else None)
        return True

    def _startup_clear(self) -> None:
        self._startup_active = False
        self._startup_samples.clear()
        self._startup_clean_at = None
        self._startup_clean_count = 0
        self._startup_context = None

    def _startup_observe(self, now: float, sample: Dict[str, Any]) -> None:
        """Bounded launch phase, keyed to the detected app, not to the policy epoch."""
        def finite(v):
            return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        launch_at = sample.get("launch_at")
        app = sample.get("launch_app")
        if not app or not finite(launch_at) or not 0 <= now - launch_at < 180.0:
            self._startup_clear()
            return
        launch_id = (app, launch_at)
        if launch_id != self._launch_id:
            self._launch_id, self._launch_ready = launch_id, False
            self._startup_clear()
        if self._launch_ready or self.objective == "quality":
            self._startup_clear()
            return
        self._startup_active = True
        q = self._startup_samples
        context = (self.epoch, self.cap, self.objective, self.tdp, self.changed_at,
                   sample.get("ac"), self.dock)
        if context != self._startup_context or (q and not .5 <= now - q[-1][0] <= 2.5):
            q.clear()
            self._startup_clean_at = None
            self._startup_clean_count = 0
        self._startup_context = context
        real, pace = sample.get("real"), sample.get("pace")
        valid = finite(real) and real >= 0 and sample.get("startup_fresh", True)
        if not valid:
            q.clear()
            self._startup_clean_at = None
            self._startup_clean_count = 0
            return
        pace_ok = (finite(pace) and pace >= PACE_RATIO.get(self.objective, PACE_MIN)
                   or pace is None and not sample.get("pace_required"))
        clean = (real >= max(DOWN_RATIO, HOLD_RATIO.get(self.objective, .97)) * self.cap
                 and pace_ok and not (sample.get("over_budget") or 0)
                 and not (sample.get("ring_miss") or 0))
        severe = real < SEVERE_RATIO * self.cap
        q.append((now, clean, severe))
        if clean:
            if self._startup_clean_at is None:
                self._startup_clean_at = now
            self._startup_clean_count += 1
            if (self._startup_clean_count >= 12 and now - self._startup_clean_at >= 11.0
                    and self.probe_from is None):
                self._launch_ready = True
                self._startup_clear()
                self._note("governor-startup-ready", age_s=round(now-launch_at, 1))
        else:
            self._startup_clean_at = None
            self._startup_clean_count = 0

    def _startup_fast_ready(self) -> bool:
        # Only unsolicited raises are debounced. Six fresh severe samples
        # are a bounded escape for sustained demand, including unknown draw.
        q = self._startup_samples
        return (len(q) == 6 and q[-1][0] - q[0][0] >= 4.0
                and q[-1][2] and sum(row[2] for row in q) >= 5)

    def _startup_recovered(self) -> bool:
        q = list(self._startup_samples)[-2:]
        return len(q) == 2 and all(row[1] for row in q)

    def _fast_guard(self, now: float, sample: Dict[str, Any]) -> bool:
        """Up fast: the last 3 s short of the cap at a binding limit get watts back at once."""
        probing = self.probe_from is not None and now - self.changed_at < 30.0
        if (self.startup_guard and self._startup_active and self.probe_from is None
                and not self._startup_fast_ready()):
            return False
        # Our own step down that did not hold is taken back after 3 s: that is not a raise, the
        # level was checked already. Anything else in Autopilot needs 5 of 6 s short.
        n = SUSTAIN_S if self.objective == "autopilot" and not probing else 3
        last = list(self.recent)[-n:]
        if self.tdp is None or self.ceiling is None or len(last) < n or None in last:
            return False
        ceiling = self._top()
        if self.tdp >= ceiling - 0.05 or now - self.fast_at < FAST_GAP_S:
            return False
        # Autopilot: the second-best of 6 s (5 of 6 short); the modes: the median of 3 s.
        med = sorted(last)[-2] if n == SUSTAIN_S else statistics.median(last)  # type: ignore[arg-type]
        if med >= SHORT_RATIO.get(self.objective, FAST_SHORT_RATIO) * self.cap or not self._binding(sample.get("draw_w")):
            return False
        severe = med < SEVERE_RATIO * self.cap
        # Do not raise for a stale median when the latest native FPS has
        # already recovered. Keep the original confirmation duration for
        # active deficits, probe rollbacks and Quality.
        if self.recovery_guard and self.probe_from is None and self.objective != "quality":
            current = last[-1]
            if not isinstance(current, (int, float)) or not math.isfinite(current):
                return False
            if current >= SHORT_RATIO.get(self.objective, FAST_SHORT_RATIO) * self.cap:
                return False
        bold = self.objective in BOLD
        if self.probe_from is not None and now - self.changed_at < 30.0:
            # The step down did not hold: back to where it came from, and a floor at this level.
            target, why = self.probe_from, "fast-restore"
        elif bold and not severe:
            return False   # a mild shortfall waits for the windows to confirm it
        elif bold:
            target, why = self.tdp + STEP_UP_W, "fast-severe"   # a collapse: 2 W, not the ceiling
        elif severe:
            target, why = ceiling, "fast-severe"   # a collapse, not a shortfall: full power now
        else:
            target, why = self.tdp + STEP_UP_W, "fast-raise"
        if self.probe_from is None and not self._response_allow_raise(now):
            return False
        self.fast = False
        self.fast_at = now
        self.healthy_since = None
        self.recent.clear()
        if why == "fast-restore":
            self._restore_acquisition(target, f"{why}:{med:.0f}/{self.cap}")
        else:
            self.probe_from = None
            self._response_write_raise(now, target, f"{why}:{med:.0f}/{self.cap}")
        return True

    def _decide(self, now: float, verdict: Dict[str, Any], temp: Optional[float]) -> None:
        assert self.tdp is not None and self.ceiling is not None
        if self.search_probe:
            if verdict["ok"] is None:
                return
            accepted = self._search_healthy(verdict) and (temp is None or temp < HOT_C)
            if self.experimental_hpcg:
                accepted = accepted and verdict.get("predictive_evidence") is True
            self._finish_search(now, accepted)
            return
        if temp is not None and temp >= HOT_C:
            # Too hot: the ceiling comes down a watt per window until it cools.
            self.thermal_ceiling = max(self._limits()["low"] or MIN_TDP_W, (self.thermal_ceiling or self.tdp) - 1.0)
            self._write(self.tdp, "hot")
            return
        if verdict["ok"] is False:
            self.healthy_since = None
            self.fast = False
            if verdict["reason"] in ("below-cap", "pace", "gpu-budget", "ring-miss"):
                if (self.startup_guard and self._startup_active and self.probe_from is None
                        and self._startup_recovered()):
                    self.fail_streak = 0
                    return
                severe = verdict.get("real", 0.0) < SEVERE_RATIO * self.cap
                self.fail_streak += 1
                self._unlock(f"window-failed:{verdict['reason']}")
                if self.probe_from is not None:
                    # The last step down did not hold a whole window: back up, a floor here.
                    target = self.probe_from if self.objective in BOLD else max(self.probe_from, self.tdp + STEP_UP_W)
                    self.fail_streak = 0
                    self._restore_acquisition(target, f"window-failed:{verdict['reason']}" + (":severe" if severe else ""))
                    return
                elif self.objective in BOLD:
                    if self.fail_streak < CONFIRM_WINDOWS:
                        return   # one window is not proof: check again before adding watts
                    target = self.tdp + (STEP_UP_W if severe else BOLD_UP_W)
                else:
                    target = self.tdp + (SEVERE_STEP_W if severe else STEP_UP_W)
                if not self._response_allow_raise(now):
                    self.fail_streak = min(self.fail_streak, CONFIRM_WINDOWS)
                    return
                self.probe_from = None
                self.fail_streak = 0
                self._response_write_raise(now, target, f"window-failed:{verdict['reason']}" + (":severe" if severe else ""))
            return
        if verdict["ok"] is not True:
            self.healthy_since = None
            self.same_windows = 0
            self.fail_streak = 0
            return
        if self.experimental_hpcg and self.probe_from is not None and verdict.get("predictive_evidence") is not True:
            self._restore_acquisition(self.probe_from, "predictive-insufficient-evidence")
            return
        if self.probe_from is not None and verdict.get("real", self.cap) < DOWN_RATIO * self.cap:
            # Our own step down made the dip: a dip is tolerated, not bought with a step. Back
            # to the level it came from, a floor here.
            self._restore_acquisition(self.probe_from, "step-dipped")
            return
        # The level holds a whole window.
        self.fail_streak = 0
        self.same_windows = self.same_windows + 1 if self.held_at_tdp else 1
        if self.probe_from is not None:
            self.probe_from = None
            prev = self.floors.get(self.cap)
            if prev and self.tdp <= prev[0] and self.model:
                self.model.record_floor_failure(self.key, f"cap{self.cap}", None)  # lighter now
        self.last_good[self.cap] = min(self.last_good.get(self.cap, self.tdp), self.tdp)
        self.lowest_ok = self.tdp if self.lowest_ok is None else min(self.lowest_ok, self.tdp)
        self.held_at_tdp = True
        if self.healthy_since is None:
            self.healthy_since = now
        if not self.learned and now - self.healthy_since >= LEARN_AFTER_S and self.model:
            self.learned = bool(self.model.record(f"{self.key}|cap{self.cap}", "tdp", self.tdp))
        if self.objective == "quality":
            return
        dips = verdict.get("p5", self.cap) < P5_RATIO.get(self.objective, 0.90) * self.cap
        if dips != self.dips:
            self.dips = dips
            if dips:
                self._note("governor-dips", tdp_w=self.tdp, p5=verdict.get("p5"), cap=self.cap)
        if dips or verdict.get("real", self.cap) < DOWN_RATIO * self.cap:
            return
        draw = verdict.get("draw")
        if self._stable_check(draw):
            self._maybe_search(now, draw, verdict)
            return
        floor = self._floor(self.cap) or self._limits()["low"] or MIN_TDP_W
        step = FAST_STEP_W if self.fast or self.objective in BOLD else STEP_DOWN_W
        target = self.tdp - step
        if isinstance(draw, (int, float)) and self.tdp - draw >= DRAW_JUMP_W:
            # The game uses clearly less than the limit: the limit goes to what it draws.
            target = min(target, draw + DRAW_MARGIN_W)
        target = max(target, floor)
        if self.experimental_hpcg:
            target = verdict.get("predictive_target")
            if target is None or self.warm or self.thermal_ceiling is not None:
                return
            target = max(target, floor)
        if target > self.tdp - 0.45:
            return
        frm = self.tdp
        if self._write(target, "window-held"):
            if not self.experimental_hpcg or self.tdp < frm - .45:
                self.probe_from = frm
                self.probe_bad = self._predictive_invalid = 0
                self.healthy_since = None
                self.learned = False
        elif self.experimental_hpcg and self.owned:
            self._restore_acquisition(frm, "predictive-write-failed")

    def is_settling(self) -> bool:
        return bool(self.flux.trial is not None or (self.kng and self.kng.transaction()) or self.search_probe or self.acquisition_restore is not None or self.restore_pending
                    or (self.experimental_hpcg and self.probe_from is not None))

    def settled(self) -> bool:
        if self.flux.trial is not None:
            return False
        """Holding a point with no TDP step for two windows: other experiments (Power Split)
        may run now without mixing into a Governor trial."""
        return bool(not (self.kng and self.kng.transaction()) and self.owned and not self.paused and not self.hold and self.cap > 0 and self.probe_from is None
                    and self.last.get("ok") is True and self.clock() - self.changed_at >= 2 * WINDOW_S)

    def at_ceiling(self) -> bool:
        """Nothing left to raise: the TDP is at its ceiling, or the Governor does not manage it."""
        if not self.owned or self.paused or self.tdp is None or self.ceiling is None:
            return True
        ceiling = self._top()
        return self.tdp >= ceiling - 0.05

    def _wrote(self, result: Any) -> Any:
        self._act_cache = None
        return result

    def _verified(self) -> Dict[str, Any]:
        """The ownership check returns the actuator's readings too: they serve the rest of the tick."""
        value = self.actuator.verify_ownership()
        self._act_cache = (self.clock(), value)
        return value

    def _act(self) -> Dict[str, Any]:
        """The actuator's readings (three sysfs files, the draw one an SMU query) once per tick:
        the service asks for the Governor's status four or five times a second (3.2.2)."""
        if not self.actuator:
            return {}
        now = self.clock()
        if self._act_cache is not None and 0.0 <= now - self._act_cache[0] < ACT_CACHE_S:
            return self._act_cache[1]
        value = self.actuator.status()
        self._act_cache = (now, value)
        return value

    def status(self) -> Dict[str, Any]:
        act = self._act()
        return {
            "enabled": self.enabled,
            "owned": self.owned,
            "restore_pending": self.restore_pending,
            "paused": self.paused,
            "objective": self.objective,
            "managing": bool(self.owned and self.cap > 0 and not self.paused),
            "tdp_w": self.tdp,
            "ceiling_w": self.ceiling,
            "thermal_ceiling_w": self.thermal_ceiling,
            "warm": self.warm,
            "floor_fail_w": self.floor_fail.get(self.cap),
            "flux": self.flux.snapshot(),
            "probing": self.flux.trial is not None or self.probe_from is not None or bool(self.kng and self.kng.transaction()),
            "implementation": "flux" if self.flux.enabled and self.objective != "quality" else "kng" if self.kng and self.kng.active else "legacy",
            "kng_available": self.kng is not None,
            "search_restore_pending": self.search_restore_pending,
            "acquisition_restore_pending": self.acquisition_restore is not None,
            "dips": self.dips,
            "stable": self.stable and not self.search_probe,
            "hold": self.hold,
            "at_ceiling": self.at_ceiling(),
            "settled": self.settled(),
            "cap": self.cap,
            "window": self.last,
            "draw_w": act.get("draw_w"),
            "observed_tdp_w": act.get("observed_tdp_w"),
            "method": act.get("method"),
        }
