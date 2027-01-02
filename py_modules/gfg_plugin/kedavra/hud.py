# SPDX-License-Identifier: GPL-3.0-or-later
"""On-screen HUD: rings with the frame rate that reaches the screen.

GFG Extreme 3.0: vendored from GSF Kedavra; GFG red accent, wolf logo, and the GFG rings
(TDP, TEMP, GEN cost) next to the engine's, with three detail levels.

The plugin renders a small BGRA bitmap once a second and publishes it atomically; the
KEDAVRA Gamescope draws it as a layer of every composited frame (kfg_hud). The numbers come
from the engine's status file, so they count real KMS page flips, generated frames included,
not what the game submits.

Rings (the look follows GFG Extreme's ring HUD, in the KEDAVRA green: dark rounded panel with
the logo, thin track, coloured arc, number in the middle, label below):
  FPS   new frames on screen per second (real + generated; with generation off, the game's own
        frames). Not the KMS flip rate: Gamescope also flips for the Steam menu and overlays,
        which made the ring read 90 while the game ran at 25. Below: the game's own fps.
  x2/x3 the current multiplier; arc = share of generated frames; label AUTO in auto mode, CAP
        and the base cap with a fixed base frame rate (x2.3 for 40 at 90 Hz)
  PACE  share of vblanks that showed a new frame (not a repeat); green when above 99.5%

File: 8 x u32 header {magic 'KFGH', version 1, width, height, corner, margin, sequence, 0},
then width * height * 4 bytes BGRA; alpha 0 outside the panel. Width 0 hides the HUD.
"""
from __future__ import annotations

import base64
from collections import OrderedDict
import json
import math
import os
import struct
import zlib
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MAGIC = 0x4847464B  # "KFGH"
VERSION = 1
HEADER = struct.Struct("<8I")
CORNERS = {"top-left": 0, "top-right": 1, "bottom-left": 2, "bottom-right": 3, "centre": 4}
DEFAULT_PATH = Path("/dev/shm/kedavra-hud.raw")

PANEL = (6, 9, 7)
TRACK = (255, 255, 255)
TRACK_ALPHA = 0.14
RED = (255, 120, 40)    # a problem (amber-red, apart from the GFG accent)
ICE = (57, 185, 244)
ACCENT = (251, 13, 0)   # GFG Extreme red
GREEN = (82, 214, 74)
YELLOW = (227, 192, 74)
GREY = (111, 125, 117)
WHITE = (242, 246, 243)
LABEL = (207, 214, 209)

Rgb = Tuple[int, int, int]


@lru_cache(maxsize=1)
def _atlas() -> Dict[str, Any]:
    from .hud_font import DATA
    return json.loads(zlib.decompress(base64.b64decode("".join(DATA))))


@lru_cache(maxsize=4)
def _logo(scale: float) -> Optional[Tuple[int, bytes]]:
    try:
        from .hud_logo import LOGO
        px, data = LOGO[f"{scale:.2f}"]
        return px, zlib.decompress(base64.b64decode(data))
    except (ImportError, KeyError, ValueError, zlib.error):
        return None


@lru_cache(maxsize=1024)
def _coverage(encoded: str) -> bytes:
    return base64.b64decode(encoded)


HUD_SIZE = 0.88      # the HUD is 12 % smaller than the 3.0.0 one
SCALES = (0.88, 1.32, 1.76)
NUMBER_RISE = 4.0    # digit centre above the ring centre when a second line follows, HUD pixels


def scale_for(height: int) -> float:
    """Atlas scale for the output height (800 p = 0.88)."""
    base = min((1.0, 1.5, 2.0), key=lambda s: abs(s - max(1.0, height / 800.0)))
    return round(base * HUD_SIZE, 2)


def _advance(font: Dict[str, Any], g: Dict[str, Any]) -> int:
    return round(g["adv"] + font["spacing"])


@lru_cache(maxsize=32)
def _digit_top(style: str) -> float:
    """Top of the digits below the top of the line box."""
    return float(_atlas()[style]["glyphs"]["0"]["y0"])


@lru_cache(maxsize=32)
def _digit_mid(style: str) -> float:
    """Middle of the digits below the top of the line box."""
    g = _atlas()[style]["glyphs"]["0"]
    return g["y0"] + g["h"] / 2.0


class Canvas:
    """BGRA pixels on an opaque rounded panel; alpha 0 outside it."""

    def __init__(self, w: int, h: int, radius: float) -> None:
        self.w, self.h = w, h
        self.px = bytearray(_panel(w, h, radius))

    @classmethod
    def plain(cls, w: int, h: int, background: Optional[bytes] = None) -> "Canvas":
        """A tile filled with the panel colour, opaque everywhere."""
        cv = cls.__new__(cls)
        cv.w, cv.h = w, h
        cv.px = bytearray(background if background is not None else bytes((PANEL[2], PANEL[1], PANEL[0], 255)) * (w * h))
        return cv

    def paste(self, x0: int, y0: int, w: int, h: int, px: bytes,
              spans: Optional[List[Tuple[int, int]]] = None) -> None:
        """Copy a tile in where the panel is (outside it stays transparent): one slice per row,
        the panel being a rounded rectangle, one opaque span per row (precomputed per panel
        size when given: the scan was a third of the HUD's CPU)."""
        for row in range(h):
            y = y0 + row
            if not 0 <= y < self.h:
                continue
            a, b = spans[y] if spans is not None else self._span(y)
            lo, hi = max(x0, a), min(x0 + w, b)
            if lo < hi:
                self.px[(y * self.w + lo) * 4:(y * self.w + hi) * 4] = px[(row * w + lo - x0) * 4:(row * w + hi - x0) * 4]

    def _span(self, y: int) -> Tuple[int, int]:
        row = self.px[y * self.w * 4:(y + 1) * self.w * 4]
        alpha = row[3::4]
        a = next((i for i, v in enumerate(alpha) if v), self.w)
        b = self.w - next((i for i, v in enumerate(reversed(alpha)) if v), self.w)
        return a, max(a, b)

    def blend(self, x: int, y: int, rgb: Rgb, a: float) -> None:
        if a <= 0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = (y * self.w + x) * 4
        if self.px[i + 3] == 0:
            return
        a = min(1.0, a)
        for k, c in ((0, rgb[2]), (1, rgb[1]), (2, rgb[0])):
            self.px[i + k] = round(self.px[i + k] + (c - self.px[i + k]) * a)

    def ring(self, cx: float, cy: float, size: float, width: float, frac: float, rgb: Rgb) -> None:
        """Track plus an arc clockwise from 12 o'clock with round caps."""
        r = (size - width) / 2.0
        half = width / 2.0
        frac = max(0.0, min(1.0, frac))
        end = frac * 2 * math.pi
        caps = [(0.0, -r), (r * math.sin(end), -r * math.cos(end))] if frac > 0 else []
        for y in range(math.floor(cy - size / 2) - 1, math.ceil(cy + size / 2) + 2):
            for x in range(math.floor(cx - size / 2) - 1, math.ceil(cx + size / 2) + 2):
                dx, dy = x + 0.5 - cx, y + 0.5 - cy
                band = max(0.0, min(1.0, half + 0.5 - abs(math.hypot(dx, dy) - r)))
                if band <= 0:
                    continue
                self.blend(x, y, TRACK, band * TRACK_ALPHA)
                if frac <= 0:
                    continue
                if frac >= 1:
                    arc = band
                else:
                    angle = math.atan2(dx, -dy) % (2 * math.pi)
                    arc = band * max(0.0, min(1.0, (end - angle) * r + 0.5))
                    for px, py in caps:
                        arc = max(arc, max(0.0, min(1.0, half + 0.5 - math.hypot(dx - px, dy - py))))
                self.blend(x, y, rgb, arc)

    def image(self, x0: int, y0: int, size: int, rgba: bytes) -> None:
        for y in range(size):
            for x in range(size):
                i = (y * size + x) * 4
                a = rgba[i + 3]
                if a:
                    self.blend(x0 + x, y0 + y, (rgba[i], rgba[i + 1], rgba[i + 2]), a / 255.0)

    def text_width(self, text: str, style: str) -> float:
        font = _atlas()[style]
        space = font["glyphs"][" "]
        return float(sum(_advance(font, font["glyphs"].get(ch, space)) for ch in text[:-1])
                     + (font["glyphs"].get(text[-1], space)["adv"] if text else 0.0))

    def text(self, cx: float, top: float, text: str, style: str, rgb: Rgb) -> None:
        """Centred on cx; top is the top of the line box."""
        font = _atlas()[style]
        space = font["glyphs"][" "]
        # Whole-pixel pen steps: small letters keep even gaps instead of jittering by rounding.
        x = float(round(cx - self.text_width(text, style) / 2.0))
        for ch in text:
            g = font["glyphs"].get(ch, space)
            cov = _coverage(g["a"])
            gx, gy = round(x + g["x0"]), round(top + g["y0"])
            for row in range(g["h"]):
                for col in range(g["w"]):
                    a = cov[row * g["w"] + col]
                    if a:
                        self.blend(gx + col, gy + row, rgb, a / 255.0)
            x += _advance(font, g)


@lru_cache(maxsize=8)
def _panel(w: int, h: int, radius: float) -> bytes:
    px = bytearray(w * h * 4)
    color = bytes((PANEL[2], PANEL[1], PANEL[0], 255))
    for y in range(h):
        for x in range(w):
            cx = min(max(x + 0.5, radius), w - radius)
            cy = min(max(y + 0.5, radius), h - radius)
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= radius * radius:
                px[(y * w + x) * 4:(y * w + x) * 4 + 4] = color
    return bytes(px)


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
    OPTIONAL = ("unsupported", "degrade", "over_budget", "ring_miss", "direct_packets", "direct_matched")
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
                   "req_multiplier", "req_base_fps", "req_auto_floor", "cap_fps",
                   "sr_model_active", "focus_active", "blade_active")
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
                    out["kms_fps"] = new * 1e9 / (last-first)
        return out


def mult_text(v: float) -> str:
    """x2.25, x3.75 exactly (quarter steps); x2.6 for 35 at 90 Hz."""
    if abs(v * 4 - round(v * 4)) < 0.01:
        return "x" + f"{round(v * 4) / 4:.2f}".rstrip("0").rstrip(".")
    return f"x{v:.1f}"


def _rate_color(v: float, target: float) -> Rgb:
    return GREEN if v >= 0.97 * target else (YELLOW if v >= 0.85 * target else RED)


def live_for(st: Dict[str, Any], rates: Optional[Dict[str, float]]) -> Dict[str, Any]:
    """What the HUD and the panel show: fps on screen, the game's fps, pace, generated share."""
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
        known = presented > 0 and not rates["flip_unknown"]
        # Older engines do not export presentation endpoints. If the
        # active engine does, keep any unverified window unknown.
        pace = rates.get("kms_pace", min(new, max(0., presented-rates["flip_uneven"])) / expected) if known else None
        return {"fps": rates.get("kms_fps", new) if known else None, "real": real,
                "pace": pace,
                "gen_share": rates["flip_gen"]/presented if known else None,
                "unsupported": rates.get("unsupported", 0.)}
    shown = rates["real"] + rates["gen"] + rates["repeat"]
    # New frames per second, never more than the flips that carried them.
    fps = min(rates["flips"], rates["real"] + rates["gen"]) if active else min(rates["flips"], real)
    return {"fps": fps, "real": real,
            "pace": 1.0 - rates["repeat"] / shown if active and shown > 0 else None,
            "gen_share": rates["gen"] / shown if active and shown > 0 else 0.0,
            # Paints per second whose game frame generation could not take (format, HDR).
            "unsupported": rates.get("unsupported", 0.0)}


def items_for(st: Dict[str, Any], rates: Optional[Dict[str, float]], accent=ACCENT) -> List[Dict[str, Any]]:
    refresh = 1e9 / st["refresh_ns"] if _num(st.get("refresh_ns")) else 90.0
    active = st.get("state") == "active"
    lv = live_for(st, rates)
    # Display a conservative lower bound when some presentations are unverified.
    # Do not feed this display-only value into Governor or session telemetry.
    partial = False
    if active and rates and not st.get("steam_ui") and lv["fps"] is None and rates.get("flip_unknown", 0) > 0:
        confirmed = rates.get("flip_real", 0) + rates.get("flip_gen", 0)
        known = confirmed + rates.get("flip_repeat", 0)
        presented = known + rates["flip_unknown"]
        if known > 0:
            refresh_ns = _num(st.get("refresh_ns"))
            hz = 1e9 / refresh_ns if refresh_ns and refresh_ns > 0 else 0
            expected = max(presented + rates.get("flip_missed", 0), hz)
            lv = {**lv, "fps": confirmed,
                  "pace": min(confirmed, max(0., known-rates.get("flip_uneven", 0))) / expected,
                  "gen_share": rates.get("flip_gen", 0) / presented}
            partial = True
    real, fps = lv["real"], lv["fps"]
    shown = (rates["real"] + rates["gen"] + rates["repeat"]) if rates else 0.0
    base = st.get("base_fps") if isinstance(st.get("base_fps"), int) else 0
    items = [{
        "size": 54, "w": 4, "frac": (fps or 0) / refresh,
        "rgb": _rate_color(fps or 0, refresh) if active else GREEN,
        "text": (f"{math.floor(fps)}+" if partial else str(round(fps))) if fps is not None else "—", "style": "fps",
        "sub": f"{round(real)} REAL" if real is not None else None, "label": "FPS"}]
    mult = st.get("multiplier") if isinstance(st.get("multiplier"), int) else 1
    gen_share = lv["gen_share"] or 0.0
    # Auto picks its cap too (30, 35, 40 or 45 at 90 Hz): x2.6 at 35, not the scheduler's 3.
    cap = st.get("cap_fps") if isinstance(st.get("cap_fps"), int) else 0
    eff = base or (cap if st.get("auto") else 0)
    if active and eff and round(refresh) % eff:
        text = mult_text(round(refresh) / eff)
    else:
        text = f"x{mult}" if active and mult > 1 else "OFF"
    label = f"CAP {base}" if base else ("AUTO" if st.get("auto") else "GEN")
    items.append({
        "size": 48, "w": 3.5, "frac": gen_share if active else 0.0, "rgb": accent if active else GREY,
        "text": text, "style": "val", "label": label})
    if active:
        new = lv["pace"]
        if new is None:
            pace_text, rgb = "—", GREY
        elif partial:
            pace_text, rgb = f"{math.floor(1000 * min(1., new)) / 10:.1f}+", YELLOW
        else:
            pace_text = f"{min(99.9, 100 * new):.1f}" if new < 0.9995 else "100"
            rgb = GREEN if new >= 0.995 else (YELLOW if new >= 0.97 else RED)
        items.append({"size": 48, "w": 3.5, "frac": new or 0., "rgb": rgb,
                      "text": pace_text, "style": "val", "label": "PACE"})
    return items


DETAIL_RINGS = {"minimal": ("FPS", "MULT"),
                "standard": ("FPS", "TDP", "MULT", "TEMP", "BATTERY", "PACE")}


def battery_ring(battery: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """The number is the time left (H:MM) on battery, AC on external power; the ring is the charge."""
    pct = _num(battery.get("percent"))
    if pct is None:
        return None
    if battery.get("external_power"):
        text = "AC"
    else:
        hours = _num(battery.get("hours_left"))
        text = f"{int(hours)}:{int(round((hours % 1) * 60)) % 60:02d}" if hours is not None and hours < 100 else "—"
    rgb = GREEN if pct >= 50 else (YELLOW if pct >= 20 else RED)
    return {"size": 48, "w": 3.5, "frac": min(1.0, pct / 100.0), "rgb": rgb, "text": text, "style": "val",
            "label": "BATTERY H"}


def gfg_items(st: Dict[str, Any], rates: Optional[Dict[str, float]], extra: Dict[str, Any],
              detail: str = "standard") -> List[Dict[str, Any]]:
    """The approved 3.0 HUD: FPS, TDP, multiplier, temperature, battery, pacing. One number per
    ring, the unit in the label, no glow."""
    accent = ICE if extra.get("sr_requested") else ACCENT
    base = items_for(st, rates, accent)
    # The real frame rate goes under the ring, so the number stays centred like the others.
    real = base[0].get("sub")
    named = {"FPS": {**base[0], "sub": None, "label": f"FPS · {real}" if real else "FPS"}, "MULT": base[1]}
    if len(base) > 2:
        named["PACE"] = {**base[2], "label": "PACE %"}
    tdp = _num(extra.get("tdp_w"))
    if tdp is not None:
        ceiling = _num(extra.get("ceiling_w")) or 15.0
        named["TDP"] = {"size": 48, "w": 3.5, "frac": tdp / max(ceiling, tdp), "rgb": accent,
                        "text": f"{tdp:.1f}" if tdp < 10 else f"{tdp:.0f}", "style": "val", "label": "TDP W"}
    temp = _num(extra.get("temp_c"))
    if temp is not None:
        named["TEMP"] = {"size": 48, "w": 3.5, "frac": min(1.0, temp / 100.0),
                         "rgb": GREEN if temp < 75 else (YELLOW if temp < 85 else RED),
                         "text": f"{temp:.0f}", "style": "val", "label": "TEMP C"}
    bat = battery_ring(extra.get("battery") or {})
    if bat is not None:
        named["BATTERY"] = bat
    order = DETAIL_RINGS.get(detail, DETAIL_RINGS["standard"])
    return [named[k] for k in order if k in named]


def _item_tile(it: Dict[str, Any], s: float, tw: int, th: int, ox: float, oy: float, label_top: float) -> bytes:
    """One ring with its number and label, drawn on a plain panel-coloured tile."""
    cv = Canvas.__new__(Canvas)
    cv.w, cv.h = tw, th
    atlas = _atlas()
    iw = it["size"] * s
    cx, cy = ox + iw / 2.0, oy
    # The ring is most of the drawing and only shows a few hundred arcs: drawn once, the number
    # and the label go on a copy.
    cv.px = bytearray(_ring_tile(tw, th, cx, cy, it["size"] * s, it["w"] * s, it["frac"], tuple(it["rgb"])))
    style = f"{it['style']}@{s}"
    inner = (it["size"] - 2 * it["w"] - 9) * s
    if it["style"] == "val" and cv.text_width(it["text"], style) > inner:
        style = f"vsm@{s}"   # x2.25, 99.7, 0:30: the smaller cut, still inside the ring
    sub_style = f"sub@{s}"
    # The digits' own middle on the ring's centre, whatever the font or the number of
    # characters; a ring with a second line lifts its number to make room for it.
    sub = it.get("sub")
    top = cy - (NUMBER_RISE * s if sub else 0.0) - _digit_mid(style)
    cv.text(cx, top, it["text"], style, WHITE)
    if sub:
        cv.text(cx, top + atlas[style]["ascent"] + 2 * s - _digit_top(sub_style), sub, sub_style, LABEL)
    cv.text(cx, label_top, it["label"], f"lab@{s}", LABEL)
    return bytes(cv.px)


RING_STEPS = 256   # arc ends a fraction of a pixel apart look the same: 1/256 of a turn


def ring_frac(frac: Any) -> float:
    """The ring's fill on the steps it is drawn at (0 for a missing value)."""
    if not isinstance(frac, (int, float)) or isinstance(frac, bool) or not math.isfinite(frac):
        return 0.0
    return round(max(0.0, min(1.0, float(frac))) * RING_STEPS) / RING_STEPS


@lru_cache(maxsize=8)
def _track(tw, th, cx, cy, size, width):
    """Fixed coverage and start cap of an opaque telemetry tile (not the benchmark)."""
    cv = Canvas.plain(tw, th)
    r = (size - width) / 2.0
    edge = width / 2.0 + 0.5
    points = []
    for y in range(max(0, math.floor(cy - size / 2) - 1), min(th, math.ceil(cy + size / 2) + 2)):
        for x in range(max(0, math.floor(cx - size / 2) - 1), min(tw, math.ceil(cx + size / 2) + 2)):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            band = min(1.0, edge - abs(math.hypot(dx, dy) - r))
            if band <= 0:
                continue
            cv.blend(x, y, TRACK, band * TRACK_ALPHA)
            start = min(1.0, edge - math.hypot(dx, dy + r))
            points.append((x, y, dx, dy, band, math.atan2(dx, -dy) % math.tau, start))
    return bytes(cv.px), tuple(points)


@lru_cache(maxsize=128)
def _ring_tile(tw: int, th: int, cx: float, cy: float, size: float, width: float, frac: float, rgb: Rgb) -> bytes:
    track, points = _track(tw, th, cx, cy, size, width)
    if frac <= 0:
        return track
    cv = Canvas.plain(tw, th, track)
    r = (size - width) / 2.0
    edge = width / 2.0 + 0.5
    end = frac * 2 * math.pi
    px, py = r * math.sin(end), -r * math.cos(end)
    for x, y, dx, dy, band, angle, start in points:
        arc = band
        if frac < 1:
            arc = max(start, band * min(1.0, (end - angle) * r + 0.5))
            if abs(dx - px) < edge and abs(dy - py) < edge:
                arc = max(arc, min(1.0, edge - math.hypot(dx - px, dy - py)))
        if arc > 0:
            cv.blend(x, y, rgb, arc)
    return bytes(cv.px)


@lru_cache(maxsize=8)
def _spans(w: int, h: int, s: float) -> List[Tuple[int, int]]:
    """The panel's opaque span on each row, for one HUD size."""
    cv = Canvas.plain(w, h, _base(w, h, s))
    return [cv._span(y) for y in range(h)]


@lru_cache(maxsize=8)
def _base(w: int, h: int, s: float) -> bytes:
    """The panel with the logo: the same for every frame of one HUD size."""
    cv = Canvas(w, h, 12 * s)
    logo = _logo(s)
    if logo:
        pad_x, pad_y, col = 8 * s, 6 * s, 54 * s
        cv.image(round(pad_x), round(pad_y + (col - logo[0]) / 2), logo[0], logo[1])
    return bytes(cv.px)


_TILES = OrderedDict()


@lru_cache(maxsize=48)
def _tile_rows(w, h, s, x0, y0, tw, th):
    """Precompute the exact clipping and byte offsets for a fixed HUD layout."""
    spans = _spans(w, h, s)
    rows = []
    for row in range(th):
        y = y0 + row
        if 0 <= y < h:
            a, b = spans[y]
            lo, hi = max(x0, a), min(x0 + tw, b)
            if lo < hi:
                rows.append((slice((y*w + lo)*4, (y*w + hi)*4),
                             slice((row*tw + lo-x0)*4, (row*tw + hi-x0)*4)))
    return tuple(rows)



def render(st: Dict[str, Any], rates: Optional[Dict[str, float]], scale: float = SCALES[0],
           items: Optional[List[Dict[str, Any]]] = None) -> Tuple[int, int, bytes]:
    s = scale
    items = items if items is not None else items_for(st, rates)
    pad_x, pad_y, gap, col, lab_h = 8 * s, 6 * s, 7 * s, 54 * s, 11 * s
    widths = [it["size"] * s for it in items]
    logo = _logo(s)
    lw = logo[0] + gap if logo else 0
    w = math.ceil(2 * pad_x + lw + sum(widths) + gap * (len(items) - 1))
    h = math.ceil(2 * pad_y + col + 2 * s + lab_h)
    cv = Canvas.plain(w, h, _base(w, h, s))
    x = pad_x + lw
    for it, iw in zip(items, widths):
        # Ring and number are drawn once per value on a tile and copied in (the HUD changes
        # every second, but each ring only shows a few dozen values): the pixels are the same
        # as drawing them here, at a fraction of the CPU.
        x0, y0 = math.floor(x) - 2, math.floor(pad_y) - 2
        x1, y1 = min(w, math.ceil(x + iw) + 3), h
        tw, th = x1 - x0, y1 - y0
        it = {**it, "frac": ring_frac(it.get("frac"))}
        key = (it["size"], it["w"], it["frac"], tuple(it["rgb"]), it["style"],
               it["text"], it.get("sub"), it["label"], s, tw, th, x - x0, pad_y + col / 2.0 - y0)
        tile = _TILES.get(key)
        if tile is None:
            if len(_TILES) >= 192:
                _TILES.popitem(last=False)
            tile = _TILES[key] = _item_tile(it, s, tw, th, x - x0, pad_y + col / 2.0 - y0, pad_y + col + 2 * s - y0)
        else:
            _TILES.move_to_end(key)
        for dest, source in _tile_rows(w, h, s, x0, y0, tw, th):
            cv.px[dest] = tile[source]
        x += iw + gap
    return w, h, bytes(cv.px)


def publish(path: Path, w: int, h: int, pixels: bytes, *, corner: str = "top-left",
            margin: int = 12, seq: int = 0, input_mode: int = 0) -> bool:
    """Atomic write; readable by the Gamescope user. w = 0 hides the HUD."""
    header = HEADER.pack(MAGIC, VERSION, w, h, CORNERS.get(corner, 0), margin, seq & 0xFFFFFFFF, input_mode)
    tmp = path.with_name(f".{path.name}.{os.getpid()}")
    try:
        with open(tmp, "wb") as f:
            f.write(header)
            f.write(pixels)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
        return True
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        return False


class Hud:
    """Called once a second by the plugin with the engine status (or None)."""

    def __init__(self, path: Path = DEFAULT_PATH) -> None:
        self.path = path
        self.rates = Rates()
        self.seq = 0
        self.last_key: Optional[tuple] = None
        self.shown = False
        self.live: Dict[str, Any] = live_for({}, None)

    def tick(self, enabled: bool, status: Optional[Dict[str, Any]], extra: Optional[Dict[str, Any]] = None,
             corner: str = "top-left", detail: str = "standard") -> bool:
        fresh = bool(status) and status.get("engine") == "running"
        rates = self.rates.update(status) if fresh else None
        if not fresh:
            self.rates.prev = None
        self.live = live_for(status or {}, rates)
        if not enabled or not fresh:
            if self.shown or self.last_key is None:
                self.shown = False
                self.last_key = ()
                return publish(self.path, 0, 0, b"", seq=self.seq)
            return True
        scale = scale_for(int(status.get("height") or 800))
        bench = (extra or {}).get("benchmark", {})
        self.seq += 1
        phase = bench.get("phase")
        if phase in ("settle", "measure", "result", "aborted") or bench.get("restore_pending"):
            w, h, px = render_benchmark(bench, scale, ICE if (extra or {}).get("sr_requested") else ACCENT)
            mode = 3 if phase == "result" and not bench.get("validating") and not bench.get("restore_pending") else 2
            self.last_key = None
            self.shown = True
            return publish(self.path,w,h,px,corner="centre",margin=0,seq=self.seq,input_mode=mode)
        items = items_for(status, rates) if extra is None else gfg_items(status, rates, extra, detail)
        # items are fresh dictionaries. Compare exactly the fields painted,
        # including the header mode, and use the same fill steps as render().
        mode = 1 if status.get("hud_input_version") == 1 else 0
        key = (scale, corner, mode, tuple(
            (it["size"], it["w"], ring_frac(it.get("frac")), tuple(it["rgb"]),
             it["style"], it["text"], it.get("sub"), it["label"]) for it in items))
        if key == self.last_key:
            # Same picture: refresh the file time only, so Gamescope keeps showing it.
            try:
                os.utime(self.path)
                return True
            except OSError:
                pass
        w, h, px = render(status, rates, scale, items)
        ok = publish(self.path, w, h, px, corner=corner, margin=round(12 * scale), seq=self.seq,
                     input_mode=mode)
        if ok:
            self.last_key = key
            self.shown = True
        return ok


def render_benchmark(bench, scale, accent=ACCENT):
    """Reuse the 3.3.3 centre panel, ring and five live telemetry cells.

    The ring shows quick scan progress; the full operation has a 15-second budget.
    Keep the existing result panel; its bottom row now accepts touch in game.
    """
    s = 1.32  # Existing panel geometry, enlarged for finger-sized result actions.
    w, h = math.ceil(380 * s), math.ceil(196 * s)
    cv = Canvas(w, h, 14 * s)
    cx = w / 2.0
    def text(y, value, style="sub", color=LABEL, x=None):
        value = str(value)
        font = f"{style}@{s}"
        while value and cv.text_width(value, font) > w - 24 * s:
            value = value[:-1]
        cv.text(cx if x is None else x, y * s, value, font, color)
    def _fmt(value, digits=0):
        return "--" if value is None else f"{value:.{digits}f}"
    result = bench.get("result") or {}
    measured = result.get("measured") or {}
    text(12, "GFG BENCHMARK", "lab", accent)
    if bench.get("phase") == "aborted":
        text(44, "BENCHMARK CANCELLED", "fps", WHITE)
        text(96, bench.get("reason") or bench.get("message") or "")
        text(150, "TAP TO CLOSE", "val", WHITE)
    elif result and not bench.get("validating") and not bench.get("restore_pending"):
        if result.get("applicable"):
            text(30, "BENCHMARK DONE", "fps", WHITE)
            text(64, str(result.get("mode", "")).upper() + " | TARGET " + _fmt(result.get("target")) + " FPS")
            text(84, _fmt(result.get("tdp"), 1) + " W | " + _fmt(measured.get("fps"), 1) + " NATIVE FPS", "val", accent)
            text(110, "APU " + _fmt(measured.get("draw_w"), 1) + " W | P99 " + _fmt(measured.get("p99_ms"), 1) + " MS")
            text(128, "STABILITY: " + ("PASSED" if result.get("passed") else "PROVISIONAL"))
            text(158, "APPLY", "val", WHITE, w * .25)
        else:
            text(30, "NO MEASURED POINT", "fps", WHITE)
            text(84, str(result.get("reason") or "NOT ENOUGH DATA"))
            text(128, "TRY AGAIN IN A STEADY SCENE")
            text(158, "RETRY", "val", WHITE, w * .25)
        text(158, "DISCARD", "val", WHITE, w * .75)
    else:
        text(28, "DO NOT TOUCH ANYTHING", "fps", WHITE)
        stage = "RESTORING" if bench.get("restore_pending") else "VERIFYING FG" if bench.get("validating") else str(bench.get("purpose") or bench.get("phase") or "MEASURING").upper()
        text(56, stage + " | " + _fmt(bench.get("tdp"), 1) + " W | TARGET " + _fmt(bench.get("target")))
        progress = min(1., max(0., float(bench.get("window_progress") or 0.)))
        cy = 104 * s
        cv.ring(cx, cy, 58 * s, 6 * s, progress, accent)
        cv.text(cx, cy - _digit_mid(f"fps@{s}"), _fmt(bench.get("native_fps")), f"fps@{s}", WHITE)
        text(84, "POINT " + str(bench.get("tested", 0)), "lab", LABEL, w * .18)
        text(106, "LOSS " + _fmt(bench.get("loss_pct"), 1) + "%", "lab", LABEL, w * .18)
        text(84, "FAST TDP SWEEP", "lab", LABEL, w * .82)
        cells = [(_fmt(bench.get("native_fps")), "FPS"), (_fmt(bench.get("gpu")) + "%", "GPU"),
                 (_fmt(bench.get("cpu")) + "%", "CPU"), (_fmt(bench.get("draw_w"), 1), "W"), (_fmt(bench.get("temp")), "C")]
        step = (w - 40 * s) / len(cells)
        for i, (value, label) in enumerate(cells):
            x = 20 * s + step * (i + .5)
            text(142, value, "val", WHITE, x)
            text(164, label, "lab", LABEL, x)
        text(182, "TAP TO CANCEL", "lab")
    return w, h, bytes(cv.px)
