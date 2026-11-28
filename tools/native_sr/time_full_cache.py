"""Time production-registration cache build and real-frame merge at the exact target.

First run compare_cached_solver.py. Full-resolution buffers are static to keep
the standalone fixture off the stack. Run from a fresh output directory on Deck
or a software Vulkan implementation. The driver name is included in the JSON.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess

import numpy as np


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('engine','matrix','out'):
        p.add_argument(key,type=Path)
    p.add_argument('--samples',type=int,default=6)
    args=p.parse_args()
    if not 2<=args.samples<=500: p.error('samples must be within 2..500')
    engine=args.engine.resolve()/'kedavra/engine'
    matrix=args.matrix.resolve()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    src=(matrix/'host.c').read_text().replace('W=128,H=80,OW=160,OH=100','W=1024,H=640,OW=1280,OH=800')
    src=src.replace('float gt[OW*OH];','static float gt[OW*OH];').replace('uint8_t raw[4][W*H*4]','static uint8_t raw[4][W*H*4]').replace('uint16_t flow[(W/4)*(H/4)*4]','static uint16_t flow[(W/4)*(H/4)*4]')
    src=src.replace('KFG_POST_SR_CACHE;p->params.radius=1','KFG_POST_SR_CACHE;p->params.radius=0')
    src=src.replace('sample<36',f'sample<{args.samples+1}').replace('sample>=4','sample>=1')
    # This host compares a runtime-registered cache to the corresponding direct solve.
    src=src.replace('if(mode==2) CHECK','if(mode==2) memcpy(direct,out,sizeof(out));\n        if(mode==2) CHECK')
    (out/'host.c').write_text(src)
    subprocess.run(['cc','-O2','-std=gnu11','-I'+str(engine),str(out/'host.c'),str(engine/'kfg_vk.c'),'-lvulkan','-lm','-o',str(out/'host')],check=True)
    result={'unit':'ms','blocks':[]}
    for name in ('RC1','SR6','SR6','RC1'):
        env=os.environ.copy()
        if name=='RC1': env['RC_R8']='1'
        log=subprocess.run([str(out/'host'),str(matrix/name)],cwd=out,env=env,capture_output=True,text=True,check=True)
        if 'FAIL' in log.stdout+log.stderr: raise RuntimeError(log.stdout+log.stderr)
        times=[list(map(float,x.split()[1:])) for x in log.stdout.splitlines() if x.startswith('T ')]
        assert len(times)==args.samples
        result['device']=log.stdout.splitlines()[0]
        result['blocks'].append({'method':name,'cache_merge_ms':times})
        for method in ('RC1','SR6'):
            v=[row for block in result['blocks'] if block['method']==method for row in block['cache_merge_ms']]
            if v: result[method]=np.percentile(v,[50,95,99],axis=0).T.round(5).tolist()
        (out/'full.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
