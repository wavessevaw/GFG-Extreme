"""Frame cadence counters used by the Governor and Dash."""
import math
from typing import Any, Dict, Optional
from .kedavra import PREDICTIVE_VERSION

# Optional scheduler decisions. Only KMS presentation counters establish FPS.
VECTOR_COUNTERS = ("vector_real", "vector_project", "vector_between", "vector_hold",
                   "vector_fallback", "vector_retimed", "vector_intent", "vector_miss")


def valid_counter(value):
    return type(value) is int and 0 <= value <= 0xffffffffffffffff


def _num(v: Any) -> Optional[float]:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
        return None
    try:
        return float(v) if math.isfinite(v) else None
    except OverflowError:
        return None


class Rates:
    """Per-second rates from consecutive engine status snapshots (cumulative counters)."""

    KEYS = ("flips", "sources", "real", "gen", "repeat")
    OPTIONAL = ("unsupported", "degrade", "over_budget", "ring_miss", "predict_pressure", "predict_project", "predict_bridge", "predict_settle", "predict_late")
    PRESENTED = ("flip_real", "flip_gen", "flip_repeat", "flip_unknown", "flip_missed", "flip_uneven", "flip_cut")

    def __init__(self) -> None:
        self.prev: Optional[Dict[str, Any]] = None

    def update(self, st: Dict[str, Any]) -> Optional[Dict[str, float]]:
        t = _num(st.get("time_ns"))
        if t is None:
            self.prev = None
            return None
        prev = self.prev
        # Counters are process-global. Never attribute a cross-game or Steam
        # UI interval to either game, nor combine different display modes.
        context = ("app_id", "steam_ui", "refresh_ns", "state", "policy",
                   "req_multiplier", "req_base_fps", "req_auto_floor")
        if prev is None or _num(prev.get("time_ns")) is None or any(prev.get(k) != st.get(k) for k in context):
            self.prev = dict(st)
            return None
        dt = (t - prev["time_ns"]) / 1e9
        if 0 <= dt < 0.2:
            return None  # retain the baseline until a measurable interval exists
        self.prev = dict(st)
        if not 0.2 <= dt <= 5.0:
            return None
        out = {}
        for k in self.KEYS:
            a, b = _num(prev.get(k)), _num(st.get(k))
            if a is None or b is None or b < a:
                return None
            out[k] = (b - a) / dt
        for k in self.OPTIONAL:
            a, b = _num(prev.get(k)), _num(st.get(k))
            out[k] = (b - a) / dt if a is not None and b is not None and b >= a else 0.0
        # Do not convert a reset or absent diagnostics to a measured zero.
        for k in VECTOR_COUNTERS:
            a, b = prev.get(k), st.get(k)
            if valid_counter(a) and valid_counter(b) and b >= a:
                out[k] = (b - a) / dt
        if any(k in st for k in self.PRESENTED):
            for k in self.PRESENTED:
                a, b = _num(prev.get(k)), _num(st.get(k))
                if a is None or b is None or b < a:
                    return None
                out[k] = (b - a) / dt
        # Both endpoints of this measurement were captured under the
        # presentation mutex. Wall-clock time includes variable work
        # between a KMS event and the status write. Use actual vblanks
        # for pace only. Never smooth, clamp up or round away a miss.
        if "flip_ontime" in st or "flip_ns" in st:
            out["kms_pace"] = None
            first, last = _num(prev.get("flip_ns")), _num(st.get("flip_ns"))
            begin, end = _num(prev.get("flip_ontime")), _num(st.get("flip_ontime"))
            period = _num(st.get("refresh_ns"))
            if (first and last and last > first and period and
                    begin is not None and end is not None and end >= begin and
                    "flip_real" in out and out["flip_unknown"] == 0):
                def count(key):
                    return st[key] - prev[key]
                new = count("flip_real") + count("flip_gen")
                shown = new + count("flip_repeat")
                regular = shown - count("flip_uneven")
                good = end - begin
                slots = max(shown + count("flip_missed"), round((last-first)/period))
                # Fail closed on incomplete counters or a detached clock.
                # A stale KMS timestamp must not produce a perfect result.
                if (shown == count("flips") and 0 <= good <= min(new, regular)
                        and slots > 0 and abs(last-first-dt*1e9) <= 1.5*period):
                    out["kms_pace"] = good / slots
        return out


def live_for(st: Dict[str, Any], rates: Optional[Dict[str, float]]) -> Dict[str, Any]:
    """Dash telemetry: fps on screen, the game's fps, pace, generated share."""
    active = st.get("state") == "active"
    if not rates or st.get("steam_ui") is True:
        # No rates yet, or Steam's own UI is on screen: its repaints are not game frames.
        return {"fps": None, "real": None, "pace": None, "gen_share": None, "unsupported": 0.0}
    real = rates["sources"]
    if active and "flip_real" in rates:
        new = rates["flip_real"] + rates["flip_gen"]
        presented = new + rates["flip_unknown"] + rates["flip_repeat"]
        refresh_ns = _num(st.get("refresh_ns"))
        refresh_hz = 1e9 / refresh_ns if refresh_ns and refresh_ns > 0 else 0
        # A long display stall can leave too few flips to reconstruct every
        # missing slot. Count the target grid over this status window as well.
        expected = max(presented + rates["flip_missed"], refresh_hz)
        unknown = rates["flip_unknown"]
        # The number of classified new frames is a lower bound. Unknown
        # flips may or may not be new; never count them as confirmed FPS.
        # A few unknowns do not invalidate the entire measurement.
        known = presented > 0 and unknown == 0
        partial = (presented > 0 and refresh_hz > 0 and
                   unknown <= min(5., refresh_hz*.06))
        lower = new if known or partial else None
        upper = new+unknown if known or partial else None
        # Path counters are decisions in this measurement interval. Only
        # confirmed flips contribute to the output rate.
        paths = {}
        if st.get("predictive_version") == PREDICTIVE_VERSION:
            paths = {"interpolating": rates.get("predict_bridge",0) + rates.get("predict_settle",0) > 0,
                     "extrapolating": rates.get("predict_project",0) > 0}
        decisions = {k: rates[k] for k in VECTOR_COUNTERS if k in rates}
        if decisions:
            paths["vector_per_second"] = decisions
        return {**paths, "fps": lower, "real": real, "output_lower":lower,
                "output_upper":upper, "output_unknown":unknown,
                "pace": rates.get("kms_pace", min(new, max(0., presented-rates["flip_uneven"])) / expected) if known else None,
                "gen_share": rates["flip_gen"]/presented if known else None,
                "unsupported": rates.get("unsupported", 0.)}
    shown = rates["real"] + rates["gen"] + rates["repeat"]
    # New frames per second, never more than the flips that carried them.
    fps = min(rates["flips"], rates["real"] + rates["gen"]) if active else min(rates["flips"], real)
    return {"fps": fps, "real": real, "output_lower":fps, "output_upper":fps, "output_unknown":0.,
            "pace": 1.0 - rates["repeat"] / shown if active and shown > 0 else None,
            "gen_share": rates["gen"] / shown if active and shown > 0 else 0.0,
            # Paints per second whose game frame generation could not take (format, HDR).
            "unsupported": rates.get("unsupported", 0.0)}


