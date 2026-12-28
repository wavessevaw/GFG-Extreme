# SPDX-License-Identifier: GPL-3.0-or-later
"""Temporal shimmer proxy for the unmodified market.cpp fixture, not device FPS.

From a replay working directory, run
  python texture_stability.py market90-20 base candidate
  python texture_stability.py market60 base candidate --slots
All samples before and after each turn use exactly the native camera specified
by the trace's queue delay. Both adjacent high-pass luminance errors are
reprojected to their halfway camera, then subtracted. This responds to moving
edge errors as well as intermittent dots. It does not classify causes.
"""
import argparse
from pathlib import Path
import math
import numpy as np
import cv2 as cv
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'eclipse102'))
from replay102 import frames

cv.setNumThreads(1)
F = 772.
X = np.arange(1280, dtype=np.float32)[None, :] - 639.5
Y = np.arange(265, dtype=np.float32)[:, None] - 399.5

def pan(j):
    return j if j < 36 else 35 if j < 43 else 35 - .82 * (j - 42)

def rays(theta):
    co, si = math.cos(theta), math.sin(theta)
    z = F / (F * co - X * si)
    return (X * co + F * si) * z, Y * z

def project(delta):
    x, y = rays(delta)
    x, y = x + 639.5, y + 399.5
    ok = (x > 5) & (x < 1274) & (y > 5) & (y < 265)
    return cv.convertMaps(np.broadcast_to(x, y.shape), y, cv.CV_16SC2), ok

def regions(j, k, hz):
    # Reference generator world size 3000 x 1360. Exclude the foreground
    # (starts below row 272) and the parallax-shifted lamp/railings.
    a, b = pan(j), pan(k)
    half = .5 * (b - a) * 1.08 / hz
    left, ok = project(half)
    right, ok2 = project(-half)
    ok &= ok2
    u, v = rays((.5 * (a + b) - 18) * 1.08 / hz)
    u, v = u + 1500, v + 680
    for t in (a, b):
        fence = (u + 19. * math.sin(.086 * t) - 132) % 520
        ok &= ~((v >= 420) & (fence >= 32) & (fence <= 162))
    # Every awning begins at v=442..469 and spans at least 330 world units.
    fabric = ok & (v >= 476) & (v < 555) & (np.abs((u - 198 + 231) % 462 - 231) < 154)
    return left, right, {'cloth': fabric, 'top': ok}

def high(img):
    y = cv.cvtColor(img[:272], cv.COLOR_RGBA2GRAY).astype(np.float32)
    return y - cv.GaussianBlur(y, (7, 7), 1.)

def show(total):
    n, dt2, dt30, err2, native2, synth2, cross = total
    if n <= 0 or native2 <= 0:
        raise ValueError("Missing or flat reference region")
    return (math.sqrt(dt2 / n), 100. * dt30 / n, math.sqrt(err2 / n),
            math.sqrt(synth2 / native2), cross / native2)

def assess(case, models, slots=False):
    scene = case.split('-')[0]
    hz = int(scene[-2:])
    src = frames(Path('visual') / (scene+'.raw'))
    streams, logs = {}, {}
    for model in models:
        path = Path(model) / case
        streams[model] = frames(path.with_suffix('.raw'))
        trace = [s.split() for s in path.with_suffix('.log').read_text().splitlines() if s.startswith('T ')]
        assert len(streams[model]) == len(trace)
        logs[model] = [(int(r[1]), r[3], int(r[4])) for r in trace]
        assert logs[model] == logs[models[0]], 'different cadence: compare timing separately'
    trace = logs[models[0]]
    first = 16 if case.endswith(('-20', '-25')) else 5
    totals, last = {}, {}
    for i, (ix, mode, delay) in enumerate(trace):
        if i < first:
            continue
        assert ix == i
        k = i - delay
        native = high(src[k])
        if last and pan(k) != pan(j):
            left, right, masks = regions(j, k, hz)
            truth = cv.remap(native, *right, cv.INTER_CUBIC)
        for model in models:
            err = high(streams[model][i]) - native
            if model in last and pan(k) != pan(j):
                cur = cv.remap(err, *right, cv.INTER_CUBIC)
                dt = cur - cv.remap(last[model], *left, cv.INTER_CUBIC)
                for region, mask in masks.items():
                    d, e, r = dt[mask], cur[mask], truth[mask]
                    s = e + r
                    row = np.array([d.size, d @ d, np.sum(np.abs(d) > 30.), e @ e,
                                    r @ r, s @ s, s @ r], np.float64)
                    if slots and region == 'cloth':
                        print(model, i, mode, region, *np.round(show(row), 5))
                    key = (model, region)
                    totals[key] = totals.get(key, 0) + row
            last[model] = err
        j = k
    print(case, 'moving pairs only: model ROI temporal_rms over30_pct spatial_rms detail_ratio native_projection samples')
    for (model, region), sums in totals.items():
        print(model, region, *np.round(show(sums), 6), int(sums[0]))
    return totals

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case')
    parser.add_argument('models', nargs='+')
    parser.add_argument('--slots', action='store_true')
    args = parser.parse_args()
    assess(args.case, args.models, args.slots)
