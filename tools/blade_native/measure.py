"""Measure four aligned stages from cached RGBA8 Kedavra readbacks and native PNGs."""
import argparse
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageDraw

parser = argparse.ArgumentParser(description=__doc__)
for name in ("replay", "bench", "inputs", "native", "out"):
    parser.add_argument(name, type=Path)
parser.add_argument("--without-focus", action="store_true", help="Also measure Blade applied directly to SR")
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
labels = ["Native 800p", "SR", "SR + Focus", "SR + Focus + Blade"]
if args.without_focus:
    labels.append("SR + Blade")
scores = {label: [] for label in labels}
previous = {}
panel = Image.new("RGB", (960, 176 * len(labels)))
size = (1280, 800)
for i in range(5):
    truth = Image.open(args.native / f"{i}.png").convert("RGB")
    sr = (args.inputs / f"{i}.rgba").read_bytes()
    focus = (args.inputs / f"{i}.focus").read_bytes()
    blade = subprocess.check_output([args.replay, args.bench, "3"], input=focus)
    frames = [truth] + [Image.frombytes("RGBA", size, raw).convert("RGB") for raw in (sr, focus, blade)]
    if args.without_focus:
        direct = subprocess.check_output([args.replay, args.bench, "1"], input=sr)
        frames.append(Image.frombytes("RGBA", size, direct).convert("RGB"))
    for j, (label, frame) in enumerate(zip(labels, frames)):
        y = np.asarray(frame, dtype=np.float32) @ np.float32([.2126, .7152, .0722])
        band = 4*y[1:-1,1:-1] - y[:-2,1:-1] - y[2:,1:-1] - y[1:-1,:-2] - y[1:-1,2:]
        if j == 0:
            ref, ref_band = y, band
        error = y - ref
        scores[label].append([float(np.sqrt(np.mean(band**2)/np.mean(ref_band**2))),
                              float(np.sqrt(np.mean((band-ref_band)**2))),
                              float(np.mean(abs(error-previous[label]))) if i else np.nan])
        previous[label] = error
        if not i:
            frame.save(args.out / f"{label}.png")
            for k, x in enumerate((125,604,1010)):
                crop = frame.crop((x,100,x+160,180)).resize((320,160), Image.Resampling.NEAREST)
                panel.paste(crop, (320*k,176*j+16))
            ImageDraw.Draw(panel).text((4,176*j), label)
panel.save(args.out / "comparison.png")
(args.out / "metrics.json").write_text(json.dumps({k:np.nanmean(v, axis=0).tolist() for k,v in scores.items()},indent=2))
