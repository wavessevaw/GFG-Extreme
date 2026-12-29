#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
deck=$(realpath "$here/../../..")
p1=$(realpath "$1")
p2=$(realpath "$2")
k1=$(realpath "$3")/kedavra
k2=$(realpath "$4")/kedavra
mkdir "$5"
cd "$5"
mkdir visual
export PYTHONPATH="$deck/tools/eclipse102${PYTHONPATH:+:$PYTHONPATH}"
export KFG_REPLAY_SPARE=1 KFG_REPLAY_ORACLE=1
unset KFG_REPLAY_PAD KFG_REPLAY_NO_ORACLE
python3 "$deck/tools/eclipse101/modules.py" "$p1/runtime/bin/gamescope" "$deck/docs/eclipse-1.0.2/shaders.json" old
python3 "$deck/tools/eclipse101/modules.py" "$p2/runtime/bin/gamescope" "$here/shaders.json" new
bash "$k1/predictive/trace_build.sh" "$PWD/old"
bash "$k2/predictive/trace_build.sh" "$PWD/new"
python3 "$deck/tools/eclipse2/foreground/scene.py" "$deck/tools/eclipse101/market.cpp"
g++ -std=c++17 -O3 -fopenmp scene.cpp -l:libcairo.so.2 -o scene
./scene 48 .012 0 >visual/pan90.raw
./scene 48 .018 0 >visual/pan60.raw
for k in pan90-45 pan60-30 pan90-39 pan60-20 pan90-uneven pan60-uneven; do
    for m in old new; do
        python3 "$deck/tools/eclipse102/replay102.py" . "$m" "$k"
    done
    python3 "$here/compare.py" "$k"
    rm -f "old/$k.raw" "new/$k.raw"
done
