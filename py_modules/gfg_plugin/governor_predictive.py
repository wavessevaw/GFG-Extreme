"""Experimental bounded-window predictive descent; no actuator or ownership state.

The original PowerGovernor alone owns writes, rollback, safety and learning.
The predictor uses only complete, post-settle windows. A lower TDP cap is
not itself evidence of lower battery consumption.
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional


def number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return float(value) if math.isfinite(value) else None
    except OverflowError:
        return None


def choose_descent(window: List[Dict[str, Any]], *, cap: int, objective: str,
                   current: float, floor: float, duration: float) -> Optional[float]:
    """Conservative one-step boundary search, faster only with measured headroom."""
    if objective == "quality":
        return None
    draws = verified_draws(window, cap=cap, current=current, duration=duration)
    if draws is None:
        return None
    peak = max(draws)
    spread = peak - min(draws)
    if spread > 1.5:
        return None
    # Guard the entire observed window, not a smoothed value from another TDP.
    # Near the boundary use a single watt and retain the existing failure floor.
    margin = (0.8 if objective == "balanced" else 0.45) + .5 * spread
    headroom = current - peak - margin
    step = min(3, max(1, math.floor(headroom))) if headroom >= 2 else 1
    target = max(floor, current - step)
    return round(target, 1) if target <= current - .95 else None


def verified_draws(window: List[Dict[str, Any]], *, cap: int, current: float,
                   duration: float) -> Optional[List[float]]:
    """Only complete, fresh, post-settle and quality-preserving evidence may commit."""
    if cap <= 0 or duration < 4 or len(window) < max(4, .8 * duration):
        return None
    draws = []
    for sample in window:
        real, pace, draw, temp = (number(sample.get(k)) for k in ("real", "pace", "draw_w", "temp_c"))
        if (real is None or real < .985 * cap or
                (sample.get("pace_required") and pace is None) or
                (pace is not None and not .99 <= pace <= 1.01) or
                draw is None or not 0 < draw <= current + .5 or
                temp is None or not 0 < temp < 80 or
                not sample.get("predictive_fresh", True)):
            return None
        for field in ("over_budget", "ring_miss"):
            value = number(sample.get(field, 0.0))
            if value is None or value != 0:
                return None
        draws.append(draw)
    return draws
