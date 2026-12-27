"""Record all SDR and float HDR frame readbacks from the real Vulkan harness."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

engine, original, candidate, proof = (Path(s).resolve() for s in sys.argv[1:5])
src = engine / "kedavra/engine"
proof.mkdir(exist_ok=True, parents=True)
code = (src / "kfg_vktest.c").read_text()
# Capture raw RGBA before metric computation and any conversion to PPM.
instrument = r"""
static void capture(const void *p, size_t size) {
    static unsigned serial;
    char path[2048];
    snprintf(path,sizeof(path),"%s/%05u",getenv("KFG_CAPTURE"),serial++);
    FILE *f = fopen(path,"wb");
    if (!f || fwrite(p,1,size,f)!=size || fclose(f)) abort();
}
"""
code = code.replace('static void write_ppm(',instrument+'\nstatic void write_ppm(')
def wrap(m):
    return m[0] + f' capture({m[3]}, (size_t){m[2]}output.width * {m[2]}output.height * {16 if m[1]=="16f" else 4});'
code,n=re.subn(r'kfg_vk_download_rgba(8|16f)\(&?vk, &(e\.|e->)output, (\w+)\);',wrap,code)
assert n>=8,n
with tempfile.TemporaryDirectory() as work:
    tmp = Path(work)
    build = tmp / "capture.c"
    build.write_text(code)
    exe = tmp / "probe"
    subprocess.run(["cc","-O2","-std=c11","-I",str(src),str(build),str(src/"kfg_vk.c"), *os.getenv("LDFLAGS","").split(), "-lvulkan","-lm","-o",str(exe)],check=True)
    for scenario in (sys.argv[5:] or ["normal"]):
        args = dict(hdr=["--scene","hdr"],normal=[],low=["--lowbase"],odd=["--scene","objects_hud","--per-phase"],hard=["--hard","--scene","h_turn64"])[scenario]
        size = "1279x799" if scenario=="odd" else "1280x800"
        for label, spv in [("A",original),("B",candidate)]:
            p = proof / (scenario+"-"+label)
            with p.with_suffix(".log").open("w") as log:
                subprocess.run([str(exe),"--spv",str(spv),"--size",size,"--json",str(p.with_suffix(".json")),*args],stdout=log,stderr=subprocess.STDOUT,check=True,env=dict(os.environ,KFG_CAPTURE=str(tmp)))
            hashes=[]
            for img in sorted(tmp.glob("[0-9]*")):
                hashes.append([img.name,img.stat().st_size,hashlib.sha256(img.read_bytes()).hexdigest()])
                img.unlink()
            assert hashes
            print(p,len(hashes),flush=True)
            p.with_suffix(".hashes").write_text(json.dumps(hashes,indent=1))
            if label=="A":
                before=hashes
            else:
                mismatches=[i for i,(a,b) in enumerate(zip(before,hashes)) if a!=b]
                assert before==hashes,(scenario,mismatches)
