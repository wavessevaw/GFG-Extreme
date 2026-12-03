"""Interleaved ABBA runs with a warmup and identical inputs, one Vulkan command buffer."""
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from PIL import Image

runner, before, after, inputs, out = map(Path, sys.argv[1:])
reference = json.loads((out / "comparison.json").read_text())
results = {}
for scene in ("game", "materials"):
    frames = [Image.open(inputs / scene / "640p" / f"{i}.png").convert("RGBA").tobytes() for i in range(5)]
    runs = []
    for label, modules in (("before", before), ("after", after), ("after", after), ("before", before)):
        run = subprocess.run([runner, modules], input=frames[0] + b"".join(frames), capture_output=True, check=True)
        measured = run.stdout[1280*800*4:]
        digest = hashlib.sha256(measured).hexdigest()
        if digest != reference[f"{scene}-{label}"]["sha256"]["full"]:
            raise ValueError(f"{scene} {label}: output differs from separate dispatches")
        times = list(map(float, run.stderr.splitlines()))[1:]
        if len(times) != 5:
            raise ValueError("Missing timestamp")
        runs.append({"version": label, "ms": times})
        results[scene] = {"runs": runs, "median_ms": {
            name: median(t for row in runs if row["version"] == name for t in row["ms"])
            for name in set(row["version"] for row in runs)}}
        (out / "stack.json").write_text(json.dumps(results, indent=2))
