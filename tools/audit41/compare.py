"""Compare complete 5:4 SDR paths using actual embedded modules on matched input frames."""
from pathlib import Path
import subprocess as sp, tempfile,sys,os,json,hashlib
from PIL import Image
from statistics import median
old,new,replay,inputs,out = map(Path,sys.argv[1:])
out.mkdir(exist_ok=True,parents=True)
def run(cmd, data):
    r=sp.run(cmd,input=data,capture_output=True,check=True,env={**os.environ,"SR_TIMING":"1"})
    return r.stdout,[float(x) for x in r.stderr.decode().splitlines() if x.replace(".","").isdigit()]
results={}
for scene in ("game","materials"):
    images=[Image.open(inputs/scene/"640p"/f"{k}.png").convert("RGBA").tobytes() for k in range(5)]
    for label,bench in (("before",old),("after",new)):
        sr,t=run([replay,bench],b"".join(images))
        n=1280*800*4
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work);jobs=[]
            for i in range(5):
                src=folder/f"{i}.rgba";src.write_bytes(sr[n*i:n*(i+1)])
                jobs.append(f"1280 800 detail=1 {src} {folder}/{i}.out 1")
            manifest=folder/"jobs";manifest.write_text("\n".join(jobs))
            log=sp.check_output([bench/"kfg_posttest","--spv",bench,"--batch",manifest],text=True)
            focus=b"".join((folder/f"{i}.out").read_bytes() for i in range(5))
            ft=[float(l.split()[-1]) for l in log.splitlines() if l.startswith("SAMPLE")]
        direct,dt=run([bench/"kfg_bladetest",bench,"1"],sr)
        stack,bt=run([bench/"kfg_bladetest",bench,"3"],focus)
        truth=b"".join(Image.open(inputs/scene/"800p"/f"{k}.png").convert("RGBA").tobytes() for k in range(5))
        import numpy as np
        def quality(raw):
            delta=np.frombuffer(raw,np.uint8).reshape(-1,4)[:,:3].astype(np.float32)-np.frombuffer(truth,np.uint8).reshape(-1,4)[:,:3]
            return float(10*np.log10(255**2/np.mean(delta**2)))
        key=scene+"-"+label
        results[key]={"ms":{"SR":median(t),"Focus":median(ft),"Blade after SR":median(dt),"Blade after Focus":median(bt)},
                      "native_psnr_db":{k:quality(v) for k,v in (("SR",sr),("Focus",focus),("SR+Blade",direct),("full",stack))},
                      "sha256":{k:hashlib.sha256(v).hexdigest() for k,v in (("SR",sr),("Focus",focus),("SR+Blade",direct),("full",stack))}}
        Image.frombytes("RGBA",(1280,800),stack[:n]).save(out/(key+".png"))
        (out/"comparison.json").write_text(json.dumps(results,indent=2))
