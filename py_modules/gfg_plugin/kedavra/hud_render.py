# SPDX-License-Identifier: GPL-3.0-or-later
"""Original GFG 4.1.0 HUD drawing primitives; no Pro features or telemetry."""
from __future__ import annotations

import base64
import sys
from bisect import bisect_left, bisect_right
import json
import math
import zlib
from functools import lru_cache
from collections import OrderedDict
from typing import Any, Dict, List, Optional, Tuple

PANEL = (6, 9, 7)
TRACK = (255, 255, 255)
TRACK_ALPHA = 0.14
RED = (255, 120, 40)    # a problem (amber-red, apart from the GFG accent)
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


def _word(rgb):
    return int.from_bytes(bytes((*reversed(rgb), 255)), sys.byteorder)


_PANEL_WORD = _word(PANEL)


@lru_cache(maxsize=4)
def _ink(rgb):
    # Match blend's arithmetic and rounding on the opaque background.
    return tuple(_word(tuple(round(b + (c - b) * (a / 255.0))
                             for c, b in zip(rgb, PANEL))) for a in range(256))


@lru_cache(maxsize=384)
def _glyph(encoded, width, rgb):
    ink = _ink(rgb)
    return tuple((i % width, i // width, ink[a], a / 255.0)
                 for i, a in enumerate(_coverage(encoded)) if a)


class Canvas:
    """BGRA pixels on an opaque rounded panel; alpha 0 outside it."""

    def __init__(self, w: int, h: int, radius: float) -> None:
        self.w, self.h = w, h
        self.px = bytearray(_panel(w, h, radius))

    @classmethod
    def plain(cls, w: int, h: int) -> "Canvas":
        """A tile filled with the panel colour, opaque everywhere."""
        cv = cls.__new__(cls)
        cv.w, cv.h = w, h
        cv.px = bytearray(bytes((PANEL[2], PANEL[1], PANEL[0], 255)) * (w * h))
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
        pixels = memoryview(self.px).cast("I")
        for ch in text:
            g = font["glyphs"].get(ch, space)
            gx, gy = round(x + g["x0"]), round(top + g["y0"])
            for col, row, ink, alpha in _glyph(g["a"], g["w"], rgb):
                px, py = gx + col, gy + row
                if 0 <= px < self.w and 0 <= py < self.h:
                    idx = py * self.w + px
                    if pixels[idx] == _PANEL_WORD:
                        pixels[idx] = ink
                    else:
                        # Antialiasing can overlap another glyph or the ring.
                        self.blend(px, py, rgb, alpha)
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


@lru_cache(maxsize=12)
def _ring_geometry(tw, th, cx, cy, size, width):
    """Cache the track and only the texels an arc can cover."""
    cv = Canvas.plain(tw, th)
    radius = (size - width) / 2.0
    edge = width / 2.0 + 0.5
    support = []
    for y in range(th):
        for x in range(tw):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            band = min(1.0, edge - abs(math.hypot(dx, dy) - radius))
            if band <= 0:
                continue
            cv.blend(x, y, TRACK, band * TRACK_ALPHA)
            angle = math.atan2(dx, -dy) % (2 * math.pi)
            start_cap = max(0.0, min(1.0, edge - math.hypot(dx, dy + radius)))
            support.append((x, y, dx, dy, band, angle, start_cap))
    support.sort(key=lambda point: point[5])
    return (bytes(cv.px), tuple(support), tuple(p[5] for p in support),
            tuple(y * tw + x for x, y, *_ in support))


@lru_cache(maxsize=12)
def _arc_images(tw, th, cx, cy, size, width, rgb):
    """Fixed pixels on either side of the moving end of a clockwise arc."""
    track, support, _, _ = _ring_geometry(tw, th, cx, cy, size, width)
    cap, filled = Canvas.plain(tw, th), Canvas.plain(tw, th)
    cap.px[:], filled.px[:] = track, track
    for x, y, _, _, band, _, start in support:
        cap.blend(x, y, rgb, start)
        filled.blend(x, y, rgb, band)
    return bytes(cap.px), bytes(filled.px)


@lru_cache(maxsize=48)
def _ring_tile(tw: int, th: int, cx: float, cy: float, size: float, width: float, frac: float, rgb: Rgb) -> bytes:
    track, support, angles, offsets = _ring_geometry(tw, th, cx, cy, size, width)
    if frac <= 0:
        return track
    cap, filled = _arc_images(tw, th, cx, cy, size, width, rgb)
    if frac >= 1:
        return filled
    radius = (size - width) / 2.0
    edge = width / 2.0 + 0.5
    end = frac * 2 * math.pi
    ex, ey = radius * math.sin(end), -radius * math.cos(end)
    split = bisect_left(angles, end)
    # Copy the nearer complete image and replace only the shorter arc.
    if split <= len(offsets) // 2:
        base, other, indices = cap, filled, offsets[:split]
    else:
        base, other, indices = filled, cap, offsets[split:]
    cv = Canvas.__new__(Canvas)
    cv.w, cv.h, cv.px = tw, th, bytearray(base)
    pixels, source = memoryview(cv.px).cast("I"), memoryview(other).cast("I")
    for idx in indices:
        pixels[idx] = source[idx]
    # The round end has radius edge. Rays outside asin(edge/radius)
    # cannot touch it. Include the half-pixel transition and wrap at 12.
    margin = max(math.asin(edge / radius), 0.5 / radius) + 1e-10 if radius > edge else math.tau
    original = memoryview(track).cast("I")
    for angle in (end, end - math.tau, end + math.tau):
        if angle + margin < 0 or angle - margin > math.tau:
            continue
        lo, hi = bisect_left(angles, angle - margin), bisect_right(angles, angle + margin)
        for x, y, dx, dy, band, theta, start in support[lo:hi]:
            arc = max(start, band * max(0.0, min(1.0, (end - theta) * radius + 0.5)),
                      min(1.0, edge - math.hypot(dx - ex, dy - ey)))
            idx = y * tw + x
            pixels[idx] = original[idx]
            cv.blend(x, y, rgb, arc)
    return bytes(cv.px)


@lru_cache(maxsize=8)
def _spans(w: int, h: int, s: float) -> List[Tuple[int, int]]:
    """The panel's opaque span on each row, for one HUD size."""
    cv = Canvas.__new__(Canvas)
    cv.w, cv.h = w, h
    cv.px = bytearray(_base(w, h, s))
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


_TILES: OrderedDict = OrderedDict()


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



def render(items: List[Dict[str, Any]], scale: float = SCALES[0]) -> Tuple[int, int, bytes]:
    s = scale
    pad_x, pad_y, gap, col, lab_h = 8 * s, 6 * s, 7 * s, 54 * s, 11 * s
    widths = [it["size"] * s for it in items]
    logo = _logo(s)
    lw = logo[0] + gap if logo else 0
    w = math.ceil(2 * pad_x + lw + sum(widths) + gap * (len(items) - 1))
    h = math.ceil(2 * pad_y + col + 2 * s + lab_h)
    cv = Canvas.__new__(Canvas)
    cv.w, cv.h, cv.px = w, h, bytearray(_base(w, h, s))
    x = pad_x + lw
    for it, iw in zip(items, widths):
        # Ring and number are drawn once per value on a tile and copied in (the HUD changes
        # every second, but each ring only shows a few dozen values): the pixels are the same
        # as drawing them here, at a fraction of the CPU.
        x0, y0 = math.floor(x) - 2, math.floor(pad_y) - 2
        x1, y1 = min(w, math.ceil(x + iw) + 3), h
        tw, th = x1 - x0, y1 - y0
        it = {**it, "frac": ring_frac(it.get("frac"))}
        key = (it["size"], it["w"], it["frac"], tuple(it["rgb"]), it["style"], it["text"],
               it.get("sub"), it["label"], s, tw, th, x-x0, pad_y+col/2.0-y0)
        tile = _TILES.get(key)
        if tile is None:
            if len(_TILES) >= 72:
                _TILES.popitem(last=False)
            tile = _TILES[key] = _item_tile(it, s, tw, th, x - x0, pad_y + col / 2.0 - y0, pad_y + col + 2 * s - y0)
        else:
            _TILES.move_to_end(key)
        for dest, source in _tile_rows(w, h, s, x0, y0, tw, th):
            cv.px[dest] = tile[source]
        x += iw + gap
    return w, h, bytes(cv.px)


