"""Offline prefix ablations for the single inverse dispatch at the fixed 5:4 ratio.

Requires the matrix output of compare_cached_solver.py. The prefix probes write
a live intermediate; compiler optimizations and the probe store affect timings.
"""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess

import numpy as np


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ['engine','matrix','out']: parser.add_argument(n,type=Path)
    a=parser.parse_args()
    eng=a.engine.resolve()/'kedavra'
    root=a.out.resolve()
    root.mkdir(parents=True,exist_ok=False)
    # Timings of one disposable runtime-registered cache. A prefix output is
    # not a reconstructed image; quality checks run in the unmodified fixture.
    host=(a.matrix/'host.c').read_text()
    host=host.replace('KFG_POST_SR_CACHE;p->params.radius=1','KFG_POST_SR_CACHE;p->params.radius=0')
    (root/'measure.c').write_text(host)
    subprocess.run(['cc','-O2','-std=gnu11','-I'+str(eng/'engine'),str(root/'measure.c'),
                    str(eng/'engine/kfg_vk.c'),'-lvulkan','-lm','-o',str(root/'measure')],check=True)
    shader=(eng/'shaders/kfg_sr_inverse.comp').read_text()
    results={}
    for name,marker,expr in [
        ('registered','    // Rejected tiles','sr4Blend'),
        ('spatial_prior','    // Dynamic forward operator','sr4Prior[(lane/5+2)*9+lane%5+2]'),
        ('normal_equation','    // Four PCG iterations','sr4H[lane*25+(lane+7)%25]+sr4P[lane]+sr4Rz'),
        ('complete',None,None)
    ]:
        dest=root/name
        shutil.copytree(a.matrix/'RC1',dest)
        if marker:
            assert shader.count(marker)==1
            probe=shader.replace(marker,'    if(u_level==STAGE_SR_CACHE){\n'
                '        if(lane<25) imageStore(dst,tile*5+ivec2(lane%5,lane/5),vec4('+expr+'));\n'
                '        return;\n    }\n'+marker)
            (dest/'prefix.comp').write_text(probe)
            subprocess.run(['glslangValidator','-V','--target-env','vulkan1.1','-I'+str(eng/'shaders'),
                            str(dest/'prefix.comp'),'-o',str(dest/'kfg_sr_inverse.spv')],check=True)
        log=subprocess.run([str(root/'measure'),str(dest)],cwd=dest,env=dict(os.environ,RC_R8='1'),
                           capture_output=True,text=True,check=True)
        times=[float(x.split()[1]) for x in log.stdout.splitlines() if x.startswith('T ')]
        assert len(times)==32
        results[name]=np.percentile(times,[50,95,99]).round(5).tolist()
    (root/'prefix.json').write_text(json.dumps({'unit':'ms','crop':'128x80 -> 160x100',
        'scope':'cumulative shader prefixes, llvmpipe Vulkan timestamps', 'p50_p95_p99':results},indent=2)+'\n')


if __name__=='__main__':
    main()
