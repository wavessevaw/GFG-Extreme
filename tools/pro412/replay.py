# SPDX-License-Identifier: GPL-3.0-or-later
"""Render independently sampled source/target images and run both Vulkan binaries."""
from pathlib import Path
import csv
import hashlib
import itertools
import os
import subprocess as sp
import sys
import cv2 as cv
import numpy as np
from score import score, frames

cv.setNumThreads(1)
tool=Path(__file__).resolve().parent
work=Path(sys.argv[1]).resolve()
proof=work/'review'
for d in (proof,work/'visual',work/'new',work/'old'):
    d.mkdir(exist_ok=True,parents=True)

def build(label,repo,shaders):
    src=Path(repo).resolve()/'kedavra'/'engine'
    folder=work/label
    sp.run(['cc','-std=c11','-O2','-I'+str(src),tool/'sequence.c',src/'kfg_vk.c',
            *os.getenv('LDFLAGS','').split(),'-lvulkan','-lm','-o',folder/'runner'],check=True)
    for p in Path(shaders).resolve().glob('*.spv'):
        (folder/p.name).symlink_to(p)
    assert len(list(folder.glob('*.spv')))==13

def indices(count,word):
    i=0
    yield i
    for gap in itertools.cycle(map(int,word)):
        i+=gap
        if i>=count:
            return
        yield i

def assess(scene,word,summary,detail):
    ref=frames(work/'visual'/(scene+'.raw'))
    rows=[]
    for label in ('old','new'):
        folder=work/label
        path=folder/(scene+'-'+word+'.raw')
        if not reuse:
            with path.open('wb') as out, path.with_suffix('.log').open('w') as log:
                with sp.Popen([folder/'runner',folder,scene[-2:],word],stdin=sp.PIPE,
                              stdout=out,stderr=log) as job:
                    for tick in indices(len(ref),word):
                        job.stdin.write(ref[tick].tobytes())
                    job.stdin.close()
                    if job.wait():raise RuntimeError(path.with_suffix('.log').read_text()[-2000:])
        gen=frames(path)
        data,summary_row=score(ref,gen,word)
        mismatch=int((gen[:,399:402,639:642,:3]!=[251,250,244]).any(axis=3).sum())
        rows.append(summary_row)
        build='4.1.1' if label=='old' else '4.1.2'
        summary.writerow([scene,word,build,*[round(x,5) for x in summary_row],mismatch])
        for r in data:
            detail.writerow([scene,word,build,*[round(x,5) for x in r]])
        print(scene,word,build,summary_row,'aim errors',mismatch,flush=True)
        if label=='new': assert not mismatch
    # Gate entire sweeps including the stop. This is not a hardware performance target.
    assert rows[1][1]<rows[0][1] and rows[1][4]<rows[0][4]

reuse=sys.argv[2:]==['--review']
if not reuse:
    build('old',sys.argv[2],sys.argv[3])
    build('new',sys.argv[4],sys.argv[5])
    sp.run(['g++','-std=c++17','-O3','-ffp-contract=off','-fopenmp','-Wno-narrowing',
            tool/'market.cpp','-l:libcairo.so.2','-o',work/'market'],check=True)
    for hz,steps,angle in [(90,72,'.012'),(60,48,'.018')]:
        with (work/'visual'/f'market{hz}.raw').open('wb') as out:
            sp.run([work/'market',str(steps),angle],stdout=out,check=True)
for label in ('new','old'):
    with (proof/(label+'.sha256')).open('w') as f:
        for path in sorted((work/label).glob('*.spv')):
            print(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name,file=f)
with (proof/'turns.csv').open('w') as output,(proof/'frames.csv').open('w') as details:
    table=csv.writer(output,lineterminator='\n')
    detail=csv.writer(details,lineterminator='\n')
    table.writerow('scene pattern pro generated mae p95_frame_mae over30_pct delta_error lap_ratio aim_pixel_errors'.split())
    detail.writerow('scene pattern pro slot phase mae over30_pct delta_sum lap_ratio'.split())
    for hz,word in [(90,'2'),(90,'3'),(60,'2'),(90,'54'),(90,'43434'),(90,'222423432')]:
        assess('market'+str(hz),word,table,detail)
