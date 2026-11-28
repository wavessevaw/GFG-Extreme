"""Replay the pinned Kedavra Vulkan cache fixture with matched observation and PCG budgets.

Run after make -C ENGINE/kedavra all:
python compare_cached_solver.py ENGINE SR6_INVERSE_COMP EMPTY_OUTPUT_DIRECTORY
The two subsequent calls to the solver in one trial share the same source observations.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image, ImageDraw


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Unexpected fixture revision at {before[:40]}")
    return text.replace(before, after)


def host(engine, out):
    src = (engine / 'engine/kfg_posttest.c').read_text().split('int main(int argc, char **argv)')[0]
    src = replace_once(src, 'W=32,H=32,OW=40,OH=40', 'W=128,H=80,OW=160,OH=100')
    src = replace_once(src, 'kfg_vk_image_create(vk,&e.cache,kfg_vk_format(KFG_FORMAT_R8),OW,OH)',
                      'kfg_vk_image_create(vk,&e.cache,getenv("RC_R8")?kfg_vk_format(KFG_FORMAT_R8):rgba,OW,OH)')
    marker = 'if(mode==0) memcpy(fallback,out,sizeof(out));'
    src = replace_once(src, marker, '''
        char name[40];
        snprintf(name,sizeof(name),"mode%d.rgba",mode);
        FILE *capture=fopen(name,"wb");
        if(!capture||fwrite(out,sizeof(out),1,capture)!=1||fclose(capture)) exit(3);
        if(mode==0) {
            FILE *truth=fopen("truth.f32","wb");
            if(!truth||fwrite(gt,sizeof(gt),1,truth)!=1||fclose(truth)) exit(3);
        }
        ''' + marker)
    marker = 'int maxdiff=0;'
    a=src.index('// Real-anchor cache plus inexpensive output merge')
    src=src[:a]+replace_once(src[a:],marker,'''
            for(int sample=0;sample<36;sample++){
                double ns[2];
                kfg_vk_begin(vk);
                if(kfg_vk_record(vk,&plan,sr4_resolve,&e)||kfg_vk_submit_wait(vk)||
                        kfg_vk_pass_times(vk,ns,2)!=2) exit(4);
                if(sample>=4) printf("T %.6f %.6f\\n",ns[0]*1e-6,ns[1]*1e-6);
            }
            '''+marker)
    src += '''
int main(int argc,char **argv) {
    kfg_vk vk;
    if(argc!=2 || kfg_vk_init(&vk,argv[1],false)) return 1;
    puts(vk.device_name);
    test_sr_inverse4(&vk);
    kfg_vk_destroy(&vk);
    return 0;
}
'''
    (out/'host.c').write_text(src)
    run('cc','-O2','-std=gnu11','-I'+str(engine/'engine'),str(out/'host.c'),
        str(engine/'engine/kfg_vk.c'),'-lvulkan','-lm','-o',str(out/'host'))


def variant(base, frames, steps, best):
    text=replace_once(base, 'for(int it=0;it<4;it++)', f'for(int it=0;it<{steps};it++)')
    gate='sr4Blend=smoothstep(0.15,0.55,conf);'
    if best:
        text=replace_once(text,gate,gate+'''
        int pick=1; float top=-1.0;
        for(int j=1;j<4;j++) {
            vec2 d=abs(fract(sr4Shift[j]-sr4Shift[0]+0.5)-0.5);
            float score=sr4Conf[j]*(min(d.x,d.y)+0.25*max(d.x,d.y));
            if(score>top){top=score;pick=j;}
        }
        for(int j=1;j<4;j++) if(j!=pick) sr4Conf[j]=0.0;
        ''')
    elif frames<4:
        pos=text.index('// Dynamic forward operator:')
        op=text[pos:].replace('i<144',f'i<{36*frames}').replace('i<100',f'i<{25*frames}')
        op=op.replace('i<80',f'i<{20*frames}').replace('g<4;',f'g<{frames};')
        op=op.replace('for(int k=0;k<9;k++) pred+=',f'if(f<{frames}) for(int k=0;k<9;k++) pred+=')
        text=text[:pos]+op
    return text


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('engine','reference','out'):
        ap.add_argument(name,type=Path)
    args=ap.parse_args()
    eng=args.engine.resolve()/'kedavra'
    out=args.out.resolve()
    out.mkdir(exist_ok=False,parents=True)
    host(eng,out)
    results={}
    reference={}
    for name,frames,steps in [('SR6',4,4),('RC1',4,4),('A',4,3),('B',4,2),
                             ('C',3,3),('D',2,4),('E',2,3),('F',2,2),('pair',2,4)]:
        dest=out/name
        dest.mkdir()
        for spv in (eng/'build').glob('*.spv'):
            shutil.copyfile(spv,dest/spv.name)
        env=os.environ.copy()
        if name=='RC1':
            env['RC_R8']='1'
        else:
            shader=variant(args.reference.read_text(),frames,steps,name=='pair')
            (dest/'trial.comp').write_text(shader)
            run('glslangValidator','-V','--target-env','vulkan1.1','-I'+str(eng/'shaders'),
                '-o',str(dest/'kfg_sr_inverse.spv'),str(dest/'trial.comp'))
        log=run(str(out/'host'),str(dest),cwd=dest,env=env,capture_output=True,text=True)
        if 'FAIL' in log.stdout+log.stderr:
            raise RuntimeError(log.stdout+log.stderr)
        samples=np.array([line.split()[1:] for line in log.stdout.splitlines() if line.startswith('T ')],float)
        assert samples.shape==(32,2)
        truth=np.fromfile(dest/'truth.f32',np.float32).reshape(100,160)
        record={}
        for mode in (0,1,2):
            rgb=np.fromfile(dest/f'mode{mode}.rgba',np.uint8).reshape(100,160,4)
            if name=='SR6': reference[mode]=rgb
            signal=rgb[:,:,0].astype(float)/255
            record[['cut','known_motion','estimated_motion'][mode]]=dict(
                psnr_db=round(float(-10*np.log10(np.mean((signal-truth)**2))),5),
                max_code_delta=int(np.abs(rgb.astype(int)-reference[mode]).max()))
        record['cache_then_merge_ms_p50_p95_p99']=np.percentile(samples,[50,95,99],axis=0).round(6).T.tolist()
        results[name]=record
    (out/'matrix.json').write_text(json.dumps(results,indent=2)+'\n')
    canvas=Image.new('RGB',(480,124),'#25292d')
    draw=ImageDraw.Draw(canvas)
    for i,(label,im) in enumerate([
        ('Native reference',Image.fromarray(np.uint8(np.clip(truth*255,0,255)))),
        ('SR.6 Cached',Image.fromarray(reference[2])),
        ('RC1',Image.frombytes('RGBA',(160,100),(out/'RC1/mode2.rgba').read_bytes()))]):
        draw.text((160*i+4,5),label,fill='white')
        canvas.paste(im.convert('RGB'),(160*i,24))
    canvas.save(out/'fixture.png')


if __name__=='__main__':
    main()
