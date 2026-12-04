"""Replay packaged Vulkan pipelines on paired 640p / native 800p frames."""
import ctypes as ct
import hashlib
import json
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

bench, engine, out = map(Path, sys.argv[1:4])
bench = bench.resolve()
out.mkdir(parents=True, exist_ok=True)
reference = engine / "research/sep6-final"
weights_file = reference / "kedavra_sep6_final.npz"
assert hashlib.sha256(weights_file.read_bytes()).hexdigest() == "d384f3d7d0df77c0e7522d75487251584ae8a9278f4b56c8a7d7f5f7a1aa6b47"
data = np.load(weights_file)
weights = data["weights"]
indices = data["indices"].astype(np.int32)
shader = (engine / "kedavra/shaders/kfg_sep6.comp").read_text()
literals = re.search(r"float\[30\]\(([^)]+)\)", shader)[1]
np.testing.assert_array_equal(weights.ravel(), np.fromstring(literals, sep=",", dtype=np.float32))
np.testing.assert_array_equal(indices, np.tile(np.arange(6), (5, 1)))

def replay(frames, options):
    run = sp.run([bench/"kfg_stacktest", bench, *options], input=b"".join(frames),
                 capture_output=True, check=True)
    pixels = np.frombuffer(run.stdout, np.uint8).reshape((len(frames), 800, 1280, 4))
    return pixels

def score(actual, native):
    # RGB code values. The temporal metric subtracts the matching native frame difference.
    err = actual[:, :, :, :3].astype(np.float32) - native[:, :, :, :3]
    mse = float(np.mean(err * err))
    return {"psnr_db": float(10*np.log10(255**2/mse)),
            "spatial_gradient_mae": float((np.abs(np.diff(err, axis=1)).mean() +
                                           np.abs(np.diff(err, axis=2)).mean())/2),
            "temporal_delta_mae": float(np.abs(np.diff(err, axis=0)).mean()) if len(err)>1 else None}

def reference_checks():
    with tempfile.TemporaryDirectory() as work:
        lib = Path(work)/"sep.so"
        sp.run(["cc", "-O2", "-shared", "-fPIC", reference/"ref_sep.c", "-o", lib, "-lm"], check=True)
        fun = ct.CDLL(str(lib)).sep
        fp = np.ctypeslib.ndpointer(np.float32, flags="C_CONTIGUOUS")
        fun.argtypes = [fp, fp, np.ctypeslib.ndpointer(np.uint8, flags="C_CONTIGUOUS"),
                        ct.c_int, ct.c_int, ct.c_int, fp, np.ctypeslib.ndpointer(np.int32, flags="C_CONTIGUOUS")]
        rng = np.random.default_rng(411)
        rgb = rng.integers(0, 256, (640,1024,3), dtype=np.uint8)
        rgba = np.pad(rgb, ((0,0),(0,0),(0,1)), constant_values=255)
        coverage = np.zeros((800,1280), np.uint8)
        expected = np.empty((800,1280,3), np.float32)
        assert fun(rgb.astype(np.float32)/255, expected, coverage, 1024,640,6, weights,indices) == 0
        assert np.all(coverage == 1)
        gpu = replay([rgba.tobytes()], ["--no-focus","--no-blade"])[0]
        delta = np.abs(gpu[:,:,:3].astype(np.int16)-np.rint(expected*255))
        assert delta.max() <= 1 and np.all(gpu[:,:,3] == 255)
        rgba[:] = (40,65,90,128)
        translucent = replay([rgba.tobytes()], ["--no-focus","--no-blade"])[0]
        assert np.all(translucent == rgba[0,0])
        return {"max_rgb_code_error": int(delta.max()), "mean_rgb_code_error": float(delta.mean()),
                "border_max": int(max(delta[0].max(), delta[-1].max(), delta[:,0].max(), delta[:,-1].max())),
                "alpha_128_preserved": True}

result = {"reference": reference_checks(), "scenes": {}}
fixtures = Path(__file__).parent/"fixtures"
for scene in ["game","holdout","materials"]:
    folder = fixtures/scene
    paths = sorted((folder/"640p").glob("*.png"))
    assert len(paths) == 5
    inputs = [Image.open(p).convert("RGBA").tobytes() for p in paths]
    native = np.stack([np.asarray(Image.open(folder/"800p"/p.name).convert("RGBA")) for p in paths])
    # Crops at 1:1, including the screen-fixed HUD in the bottom third of gameplay.
    crops = [(400,240,784,496),(360,530,744,786)]
    panel = Image.new("RGB", (384*3, 24+len(crops)*256))
    modes = {"sr":["--no-focus","--no-blade"], "sr_focus":["--no-blade"],
             "sr_blade":["--no-focus"], "full":[]}
    rows = result["scenes"][scene] = {}
    for model, extra in [("audit2",["--audit-reference"]),("sep6",[])]:
        rows[model] = {}
        for mode, args in modes.items():
            output = replay(inputs, extra+args)
            rows[model][mode] = score(output,native)
            if mode == "full":
                frame = Image.fromarray(output[0])
                for i, crop in enumerate(crops):
                    panel.paste(frame.crop(crop),(384 if model=="audit2" else 768,24+i*256))
    for i,crop in enumerate(crops):
        panel.paste(Image.fromarray(native[0]).crop(crop),(0,24+i*256))
    for i,label in enumerate(["Native 800p","Audit.2 + Focus + Blade","Sep6 + Focus + Blade"]):
        ImageDraw.Draw(panel).text((i*384+5,4),label,fill="white")
    panel.save(out/(scene+".png"))
(out/"quality.json").write_text(json.dumps(result,indent=2)+"\n")
