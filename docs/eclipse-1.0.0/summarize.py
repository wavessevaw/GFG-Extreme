# SPDX-License-Identifier: GPL-3.0-or-later
"""Rebuild the Eclipse paired comparison from slots.csv, or collect fresh low.py runs."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import fmean

runs = ('test1', 'combo')
extra = 'orbit reverse grain shake brake strafe whip slow'.split()
cases = {k: (40, 45, 50) if k in ('cloak', 'cross') else (45,)
         for k in ['cloak', 'cross', 'freedoom1', 'freedoom2', *extra]}
fields = 'scene fps tick mode delay phase mae bad32 temporal grid ghost missing repeat border_sum'.split()
metrics = 'mae bad32 temporal grid border_sum ghost missing'.split()
base = Path(__file__).resolve().parent


def read(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def write(path, columns, rows):
    with path.open('w', newline='') as f:
        table = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
        table.writeheader()
        table.writerows(rows)


def collect(root, archive):
    rows = []
    for scene, rates in cases.items():
        for rate in rates:
            name = f'{scene}-{rate}.csv'
            for run in runs:
                path = root / ('cap45-' + run) / name
                if archive and run == 'test1' and scene not in extra:
                    if path.read_bytes() != (archive / name).read_bytes():
                        raise ValueError(f'Archived Test 1 differs in {name}')
                data = read(path)
                if not data or any(r['scene'] != scene or float(r['fps']) != rate/2 for r in data):
                    raise ValueError(path)
                rows.extend(dict(run=run, **r) for r in data)
    write(base / 'slots.csv', ['run', *fields], rows)


def paired(data):
    groups = defaultdict(lambda: {run: {} for run in runs})
    for r in data:
        key = r['scene'], float(r['fps'])
        tick = int(r['tick'])
        seq = groups[key][r['run']]
        if tick in seq:
            raise ValueError(f'Duplicate {key} {tick}')
        seq[tick] = r
    if groups.keys() != {(k, r/2) for k, rates in cases.items() for r in rates}:
        raise ValueError('Missing or unexpected runs')
    for key, group in groups.items():
        a, b = [group[run] for run in runs]
        if a.keys() != b.keys() or max(a) - min(a) + 1 != len(a):
            raise ValueError(f'Unmatched slots {key}')
        for t in a:
            if any(a[t][k] != b[t][k] for k in ('mode', 'delay', 'phase')):
                raise ValueError(f'Different phase {key} {t}')
        yield key, [(a[t], b[t]) for t in sorted(a)]


def score(label, fps, pairs):
    rows = list(zip(*pairs))
    result = dict(scene=label, fps=fps, slots=len(pairs))
    for tag, seq in zip(('test1', 'eclipse'), rows):
        result[tag + '_repeats'] = sum(int(x['repeat']) for x in seq)
    for k in metrics:
        a, b = (fmean(float(x[k]) for x in col) if col[0][k] else None for col in rows)
        result[k + '_test1'] = a
        result[k + '_eclipse'] = b
        result[k + '_delta_pct'] = 100 * (b/a - 1) if a else None
    return result


def display(s):
    def fmt(x):
        return f'{x:+.2f}%'.replace('.', ',').replace('-', '−')
    changes = [fmt(s[k + '_delta_pct']) for k in metrics[:5]]
    return '| ' + ' | '.join([s['scene'], str(s['fps']).replace('.', ','), str(s['slots']), *changes]) + ' |'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--collect', type=Path, help='Root of cap45-test1 and cap45-combo')
    parser.add_argument('--archive', type=Path, help='Compare original raw Test 1 CSVs during collection')
    opt = parser.parse_args()
    if opt.collect:
        collect(opt.collect, opt.archive)
    groups = dict(paired(read(base / 'slots.csv')))
    scores = [score(k, f, pairs) for (k, f), pairs in groups.items()]
    for group, fps in [('cloak', '20–25'), ('cross', '20–25'), ('freedoom', 22.5)]:
        scores.append(score(group + ' Σ', fps, [p for (k, _), v in groups.items() if k.startswith(group) for p in v]))
    write(base / 'summary.csv', list(scores[0]), scores)
    for row in scores:
        print(display(row))


if __name__ == '__main__':
    main()
