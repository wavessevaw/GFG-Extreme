#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Run from the release checkout with the four pinned engine checkouts,
# the published 1.0.1 ELF and the exact six candidate modules.
set -euo pipefail
tool=$(cd "$(dirname "$0")" && pwd)
d=$(realpath -m "$3")
mkdir -p "$d"/{visual,old,new,pro,lite,review}
python3 "$tool/../eclipse101/modules.py" "$1" "$tool/../../docs/eclipse-1.0.1/shaders.json" "$d/old"
cp "$2"/kfg_*.spv "$d/new/"
k="$PWD/engine/kedavra"
bash "$k/predictive/trace_build.sh" "$d/old" "$PWD/control-engine/kedavra/gamescope/src/kfg"
bash "$k/predictive/trace_build.sh" "$d/new"
g++ -std=c++17 -O3 -ffp-contract=off -fopenmp -Wno-narrowing "$tool/../eclipse101/market.cpp" -l:libcairo.so.2 -o "$d/market"
export OMP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
unset KFG_REPLAY_PAD
"$d/market" 72 .012 >"$d/visual/market90.raw"
"$d/market" 48 .018 >"$d/visual/market60.raw"
for name in Pro Lite; do
  model=${name,,}
  if [[ $model == pro ]]; then
    v=4.1.1
    digest=541ae2bf813db0c81b4261a6071c07e10bf5f646de7cd846af43ef32dd6e8c29
  else
    v=4.1.2
    digest=9d9750bf1b9e9b83ef76297ba7c6d7e0efe97e5138051df36bb5b37097629c36
  fi
  url="https://github.com/wavessevaw/GFG-Extreme/releases/download/v$v-$name/GFG-Extreme-v${v//./_}-$name.zip"
  curl -fLSs --retry 3 "$url" -o "$d/$model.zip"
  echo "$digest  $d/$model.zip" | sha256sum -c -
  unzip -p "$d/$model.zip" '*/runtime/bin/gamescope' >"$d/$name.elf"
  python3 "$tool/extract.py" "$d/$name.elf" "$tool/$name.json" "$d/$model"
  e="$PWD/$model-engine/kedavra/engine"
  cc -std=c11 -O2 -I"$e" "$tool/classic.c" "$e/kfg_vk.c" -lm -lvulkan -o "$d/$model/classic"
  python3 "$tool/replay102.py" "$d" "$model" market90 market60
done
for model in old new; do
  python3 "$tool/replay102.py" "$d" "$model" market90 market60 market90-uneven market60-uneven market90-20 market90-25
  for log in "$d/$model/"*.log; do
    awk '$1=="T"{print $2,$3,$4,$5,$6} $1=="CURRENT"{print $0}' "$log" > "$d/review/$model-$(basename "$log").txt"
  done
done
(cd "$d/new" && sha256sum *.spv) > "$d/review/ship.sha256"
cat "$d/review/ship.sha256"
stat -c '%n %s' "$d/new/"*.spv
python3 "$tool/score.py" "$d"
# Isolate field selection from panel scheduling. Do not infer GPU
# execution time or simulate missed deadlines on the software driver.
mkdir -p "$d/base"
cp "$d/new/"*.spv "$d/new/trace" "$d/base/"
KFG_REPLAY_SPARE=0 python3 "$tool/replay102.py" "$d" base market90 market60
python3 "$tool/score.py" "$d" --budget
python3 "$tool/motion.py" "$d"
python3 "$tool/movie.py" "$d"
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$d/review/Eclipse-1.0.2-turns.mp4")" = 365
(cd "$d/review" && sha256sum *.mp4 *.png *.csv >SHA256SUMS.txt)
