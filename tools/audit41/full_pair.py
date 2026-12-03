"""Score a generated midpoint against an independently rendered native game tick."""
from pathlib import Path
import tempfile, subprocess as sp, sys, json, os
import numpy as np
from PIL import Image
pair,sr,old,new,inputs,out = map(Path,sys.argv[1:])
raw=b"".join(Image.open(inputs/"game/640p"/f"{i}.png").convert("RGBA").tobytes() for i in (0,2))
truth=np.asarray(Image.open(inputs/"game/800p/1.png").convert("RGB"),np.float32)
rows={}
for label,bench in (("before",old),("after",new)):
    gen=sp.run([pair,bench,"rgba"],input=raw,capture_output=True,check=True)
    scaled=sp.check_output([sr,bench],input=gen.stdout)
    with tempfile.TemporaryDirectory() as work:
        d=Path(work); (d/"sr").write_bytes(scaled)
        (d/"batch").write_text(f"1280 800 detail=1 {d}/sr {d}/focus 1\n")
        sp.run([bench/"kfg_posttest","--spv",bench,"--batch",d/"batch"],stdout=sp.DEVNULL,check=True)
        final=sp.check_output([bench/"kfg_bladetest",bench,"3"],input=(d/"focus").read_bytes())
    im=Image.frombytes("RGBA",(1280,800),final).convert("RGB")
    im.save(out/f"midpoint-{label}.png")
    rows[label]={"warp":gen.stderr.decode().strip(),"psnr_db":float(10*np.log10(255**2/np.mean((np.asarray(im)-truth)**2)))}
(out/"midpoint.json").write_text(json.dumps(rows,indent=2))
