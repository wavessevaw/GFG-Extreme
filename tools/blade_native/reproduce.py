"""Replay a pair of five-frame 640p/800p PNG sequences through the shipped Vulkan modules."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
for name in ("sr_replay", "bench", "scene", "out"):
    parser.add_argument(name, type=Path)
args = parser.parse_args()
bench = args.bench.resolve()
with tempfile.TemporaryDirectory() as work:
    cache = Path(work)
    inputs = []
    for i in range(5):
        with Image.open(args.scene / "640p" / f"{i}.png") as im:
            if im.size != (1024, 640):
                raise ValueError(f"Unexpected 640p frame size {im.size}")
            inputs.append(im.convert("RGBA").tobytes())
    result = subprocess.check_output([args.sr_replay.resolve(), bench], input=b"".join(inputs))
    size = 1280 * 800 * 4
    if len(result) != len(inputs) * size:
        raise ValueError("Incomplete SR readback")
    jobs = []
    for i in range(len(inputs)):
        src = cache / f"{i}.rgba"
        src.write_bytes(result[i*size:(i+1)*size])
        jobs.append(f"1280 800 detail=1 {src} {cache}/{i}.focus 1")
    batch = cache / "jobs"
    batch.write_text("\n".join(jobs) + "\n")
    subprocess.run([bench/"kfg_posttest", "--spv", bench, "--batch", batch], check=True)
    subprocess.run([sys.executable, Path(__file__).with_name("measure.py"), bench/"kfg_bladetest",
                    bench, cache, args.scene/"800p", args.out, "--without-focus"], check=True)
