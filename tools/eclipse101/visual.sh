#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Arguments: 1.0.0 ELF, extracted 1.0.1 shaders, two Kedavra source trees, scratch directory.
set -euo pipefail
tool=$(cd "$(dirname "$0")" && pwd)
d=$(realpath -m "$5")
mkdir -p "$d"/{visual,base,ship,review}
python3 "$tool/modules.py" "$1" "$tool/1.0.0.json" "$d/base"
cp "$2"/kfg_*.spv "$d/ship/"
bash "$3/predictive/trace_build.sh" "$d/base"
bash "$4/predictive/trace_build.sh" "$d/ship"
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp -Wno-narrowing "$tool/market.cpp" -l:libcairo.so.2 -o "$d/market"
export OMP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
"$d/market" 72 .012 >"$d/visual/market.raw"
python3 "$tool/forest.py" >"$d/visual/bank.raw"
PYTHONPATH="$4/predictive" python3 -c 'import sys;from orbit import make; [a.tofile(sys.stdout.buffer) for a in make("orbit",27,.81)]' >"$d/visual/orbit.raw"
for model in base ship; do
  python3 "$tool/replay.py" "$d" "$model" market:20 market:25 market:30 market:45 bank:30 bank:45 orbit:jitter orbit:late
  (cd "$d/$model" && sha256sum *.spv) > "$d/review/$model.sha256"
  for rate in 20 25 30 45; do
    awk '$1=="T"{print $2,$3,$4,$5,$6}' "$d/$model/market:$rate.log" >"$d/review/$model-$rate.txt"
  done
done
python3 "$tool/pace.py" "$d" base ship "$d/review/pace.csv" --check
PYTHONPATH="$4/predictive" python3 "$tool/travel.py" "$d" base ship "$d/review/travel.csv" --check
python3 "$tool/measure.py" "$d" base ship "$d/review/slots.csv" --check
python3 "$tool/compare.py" "$d" base ship "$d/review"
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$d/Eclipse-1.0.1-turns.mp4")" = 636
mv "$d/Eclipse-1.0.1-turns.mp4" "$d/review/"
cat "$d/review/ship.sha256"
(cd "$d/review" && sha256sum *.mp4 *.png > SHA256SUMS.txt)
