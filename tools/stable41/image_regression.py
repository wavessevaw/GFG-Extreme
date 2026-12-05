"""Compare exact output pixels of the pinned Audit.2 and RC.1 shaders."""
import hashlib
import json
from pathlib import Path
import subprocess as sp
import sys
import numpy as np
from PIL import Image

harness, old, rc, fixtures, output = map(Path, sys.argv[1:])
output.mkdir(parents=True, exist_ok=True)
modes = {"sr": ["--no-focus", "--no-blade"], "sr_focus": ["--no-blade"], "sr_blade": ["--no-focus"], "full": []}
def replay(binary, modules, args, data, count):
    run = sp.run([str(binary.resolve()), str(modules.resolve()), *args], input=data, capture_output=True, check=True)
    pixels = np.frombuffer(run.stdout, np.uint8).reshape(count, 800, 1280, 4)
    return pixels
def score(actual, native):
    err = actual[:, :, :, :3].astype(np.float32) - native[:, :, :, :3]
    mse = np.mean(err**2)
    return {"psnr_db": float(10*np.log10(255**2/max(float(mse), 1e-12))),
            "gradient_mae": float((np.abs(np.diff(err, axis=1)).mean()+np.abs(np.diff(err, axis=2)).mean())/2),
            "temporal_delta_mae": float(np.abs(np.diff(err, axis=0)).mean())}
rows = {}
for scene in ("game", "holdout", "materials"):
    folder = fixtures/scene
    paths = sorted((folder/"640p").glob("*.png"))
    assert len(paths) == 5
    inputs = b"".join(Image.open(p).convert("RGBA").tobytes() for p in paths)
    native = np.stack([np.asarray(Image.open(folder/"800p"/p.name).convert("RGBA")) for p in paths])
    rows[scene] = {}
    for mode, args in modes.items():
        before = replay(harness, old, args, inputs, len(paths))
        after = replay(harness, rc, args, inputs, len(paths))
        assert np.array_equal(before, after), (scene, mode)
        rows[scene][mode] = {"identical_frames": len(paths), "sha256": hashlib.sha256(after.tobytes()).hexdigest(), **score(after,native)}
        if mode == "full":
            shipping = replay(rc/"kfg_stacktest", rc, [], inputs, len(paths))
            assert np.array_equal(shipping, after), (scene, "shipping harness")
            Image.fromarray(after[0]).save(output/(scene+".png"))
# The first and last identical input must reconstruct identically despite different intermediate frames.
a = np.zeros((640,1024,4), np.uint8); a[:] = (40,90,120,255)
b = a.copy(); b[::2,::2,:3] = 220
sequence = a.tobytes()+b.tobytes()+a.tobytes()
for mode,args in modes.items():
    out = replay(harness, rc, args, sequence, 3)
    assert np.array_equal(out[0], out[2]), (mode,"history contamination")
(output/"image-regression.json").write_text(json.dumps({"scenes":rows,"same_input_after_changed_frame":True},indent=2)+"\n")
print("PASS: 60 paired frame/mode comparisons, shipping full-stack cross-check and history independence")
