# SPDX-License-Identifier: GPL-3.0-or-later
"""Run after check.py. Compare the same camera and pixel crop, at 1/10 speed."""
import argparse
import csv
from pathlib import Path
import subprocess
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'eclipse102'))
from replay102 import frames
from motion import measure


def title(y, x, label, size, color='white'):
    font = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    return f"drawtext=fontfile={font}:text='{label}':x={x}:y={y}:fontsize={size}:fontcolor={color}"


def export(root, hz, fps):
    name = f'market{hz}-{fps}'
    streams = [frames(root / 'visual' / f'market{hz}.raw')]
    streams += [frames(root / side / f'{name}.raw') for side in ('old', 'new')]
    assert len(streams[1]) == len(streams[2]) <= len(streams[0])
    rows = ['Нативный рендер тестовой сцены', f'Eclipse 2.0.0 beta 1    /    {fps} → {hz}',
            f'Изменённый алгоритм    /    {fps} → {hz}']
    filters = [title(15, 18, 'ECLIPSE    /    Поворот и остановка', 23),
               title(17, 695, 'Vulkan · CPU   /   1280 × 800   /   замедлено в 10 раз', 17, '0xc5beda')]
    for j, (label, color) in enumerate(zip(rows, ['0xa2e9db', '0xfcd8ad', '0xdbc0ff'])):
        filters.append(title(59 + j*277, 18, label, 18, color))
    dst = root / 'review' / name
    cmd = ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-s', '1280x886',
           '-pix_fmt', 'rgba', '-framerate', str(hz//10), '-i', '-', '-filter_threads', '1',
           '-vf', ','.join(filters), '-an', '-vcodec', 'libx264', '-threads', '2',
           '-preset', 'veryfast', '-crf', '11', '-pix_fmt', 'yuv420p', str(dst.with_suffix('.mp4'))]
    with dst.with_suffix('.csv').open('w', newline='') as csvfile, subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        writer = csv.writer(csvfile, lineterminator='\n')
        writer.writerow(['slot', 'native_slot', 'native_step', 'beta1_step', 'candidate_step'])
        last = None
        for i in range(len(streams[1])):
            # Both traces switch from two slots to one on the LCD restart.
            delay = 2 if hz == 90 or i <= 43 else 1
            slot = max(0, i-delay)
            group = [streams[0][slot], streams[1][i], streams[2][i]]
            cur = [cv.cvtColor(im[:265], cv.COLOR_RGBA2GRAY) for im in group]
            if last:
                writer.writerow([i, slot] + [round(measure(a, b)[0]*hz/1.08, 5) for a, b in zip(last, cur)])
            last = cur
            if i < 16:
                continue
            canvas = np.full((886, 1280, 4), (24, 21, 34, 255), np.uint8)
            for j, img in enumerate(group):
                y = 87 + j*277
                canvas[y:y+240] = img[116:356]
            enc.stdin.write(canvas.tobytes())
    if enc.returncode:
        raise subprocess.CalledProcessError(enc.returncode, cmd)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    args = parser.parse_args()
    export(args.root, 60, 25)
    export(args.root, 90, 20)
