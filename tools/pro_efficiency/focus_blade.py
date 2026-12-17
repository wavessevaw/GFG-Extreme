"""SDR regression. Arguments: Test 2 bench, Test 3 bench, optional opaque 1280x800 RGBA frames.
The candidate recorder is used for both shader sets. Before Test 3 the compositor
passed flag 0 to Blade even when native Focus was active, hence the two-step replay.
"""
from pathlib import Path
import json
import subprocess
import sys
import numpy as np
from PIL import Image, ImageDraw

old, new = map(lambda x: Path(x).resolve(), sys.argv[1:3])
size = (1280, 800)
weights = np.array([.2126, .7152, .0722], dtype=np.float32)


def cases():
    y, x = np.indices(size[::-1])
    rng = np.random.default_rng(411)
    for name, a in (
        ("ridges", 116 + 28 * np.sin(.78*x + .17*y) + 10 * np.cos(1.7*y)),
        ("diagonal", 74 + 80 * ((x//3+y//4) % 2)),
        ("texture", rng.integers(80, 175, x.shape)),
        ("flat", np.full(x.shape, 88)),
        ("hard", np.where((x//12 + y//13) % 2, 255, 0)),
    ):
        yield name, Image.fromarray(a.astype('uint8')).convert('RGBA')
    labels = Image.new("RGBA", size, (55, 55, 55, 255))
    draw = ImageDraw.Draw(labels)
    for row in range(0, 788, 17):
        draw.text((10, row), "HEALTH  100%   1280x800   60 FPS   " * 7, fill=(150, 155, 162, 255))
    yield "small_text", labels
    for i, name in enumerate(sys.argv[3:]):
        p = Path(name)
        img = Image.frombytes('RGBA', size, p.read_bytes()) if p.suffix == '.rgba' else Image.open(p).convert("RGBA").resize(size)
        yield f"sample_{i}", img


def replay(bench, data, *flags, blade=None):
    cmd = ([new/"kfg_stacktest", bench, *flags] if blade is None else
           [new/"kfg_bladetest", bench, str(blade)])
    out = subprocess.run(cmd, input=data, capture_output=True, check=True).stdout
    assert len(out) == 1280*800*4
    return np.frombuffer(out, np.uint8).reshape(800, 1280, 4)


def luma(x):
    return np.einsum("...i,i->...", x[..., :3], weights)


def energy(y):
    return float(sum(np.mean(np.diff(y, axis=i)**2, dtype=np.float64) for i in [0, 1]))


for name, image in cases():
    for sr in [False, True]:
        raw = (image.resize((1024, 640), Image.Resampling.LANCZOS) if sr else image).tobytes()
        args = [] if sr else ["--native"]
        for flag in [("--no-focus",), ("--no-blade",)] + ([("--no-blade", "--no-focus")] if sr else []):
            assert np.array_equal(replay(new, raw, *args, *flag), replay(old, raw, *args, *flag)), (name, sr, flag)
        focus = replay(new, raw, *args, "--no-blade")
        previous = replay(old, raw) if sr else replay(old, focus.tobytes(), blade=0)
        final = replay(new, raw, *args)
        assert np.array_equal(final[...,3], focus[...,3])
        f = luma(focus)
        p = np.pad(f, 1, mode="edge")
        hp = f - .25*(p[2:,1:-1] + p[:-2,1:-1] + p[1:-1,2:] + p[1:-1,:-2])
        step = luma(final)-f
        # Allow numerical noise in evaluating the sign at a flat point.
        assert not np.any(step * hp < -.01), (name, sr)
        assert energy(luma(final)) + 1e-5 >= energy(f)
        if name == 'flat' or (name == 'hard' and not sr):
            assert np.array_equal(final, focus)
        if name in ("ridges", "texture", "small_text"):
            assert energy(luma(final)) > energy(f)
        print(json.dumps(dict(name=name, sr=sr, focus=energy(f), test2=energy(luma(previous)),
                              test3=energy(luma(final)), changed=int((abs(step)>.5).sum()),
                              opposite_before=int(((luma(previous)-f)*hp < -.01).sum()),
                              min_step=float(step.min()), max_step=float(step.max()))), flush=True)
