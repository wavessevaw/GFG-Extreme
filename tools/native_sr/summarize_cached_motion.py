"""Summarize paired cached_motion.c runs and make matched reference panels."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clips',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    report={}
    for log in sorted(args.clips.glob('*-RC1.csv')):
        name=log.stem.removesuffix('-RC1')
        groups={'real':[],'generated':[]}
        for f in sorted(args.clips.glob(name+'-RC1-*-output.rgba')):
            rgb=np.fromfile(f,np.uint8).astype(float)
            before=np.fromfile(str(f).replace('-RC1-','-SR6-'),np.uint8)
            truth=np.fromfile(str(f).replace('-output.rgba','-truth.rgba'),np.uint8)
            error=(rgb-truth).reshape(100,160,4)[:,:,:3]
            psnr=float(-10*np.log10(max(np.mean(error**2)/65025,1e-12)))
            group='real' if f.name.endswith('-0-output.rgba') else 'generated'
            groups[group].append((np.abs(rgb-before).max(),psnr))
        stats={}
        for group,rows in groups.items():
            if rows:
                stats[group]={'frames':len(rows),'max_code_delta':int(max(x[0] for x in rows)),
                              'PSNR_mean_dB':round(float(np.mean([x[1] for x in rows])),5)}
        phases={}
        for frame,phase,stage,duration in csv.reader(log.open()):
            if int(frame)<4: continue
            phases.setdefault(stage+(' real' if float(phase)==1 else ' generated'),[]).append(float(duration))
        stats['RC1_software_dispatch_ms_p50_p95_p99']={k:np.percentile(v,[50,95,99]).round(5).tolist() for k,v in phases.items()}
        report[name]=stats
    (args.out/'motion.json').write_text(json.dumps(report,indent=2)+'\n')
    def panel(frame,phase,low):
        items=[]
        for v,role,label in [('RC1','source','640p source crop'),('SR6','output','SR.6 Cached'),('RC1','output','RC1'),('RC1','truth','Native reference')]:
            if role=='source' and not low: continue
            file=args.clips/f'h_courtyard_reversal-3-{v}-{frame:02}-{phase}-{role}.rgba'
            size=(128,80) if role=='source' else (160,100)
            items.append((Image.frombytes('RGBA',size,file.read_bytes()).convert('RGB'),label))
        out=Image.new('RGB',(160*len(items),124),'#25292d')
        draw=ImageDraw.Draw(out)
        for i,(im,label) in enumerate(items):
            draw.text((i*160+4,5),label,fill='white')
            out.paste(im,(i*160+(160-im.width)//2,24+(100-im.height)//2))
        return out
    panel(6,0,True).save(args.out/'scene.png')
    raw=b''.join(panel(i,k,False).tobytes() for i in range(4,9) for k in (1,2,0))
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-s','480x124','-r','10','-pix_fmt','rgb24',
                    '-i','-','-c:v','libx264','-crf','14','-pix_fmt','yuv420p',str(args.out/'motion.mp4')],input=raw,check=True)


if __name__=='__main__':
    main()
