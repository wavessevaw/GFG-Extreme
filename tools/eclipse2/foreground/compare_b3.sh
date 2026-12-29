#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Usage: bash compare_b3.sh PATH_TO_KEDAVRA_BETA2 PATH_TO_KEDAVRA_BETA3 NEW_OUTPUT_DIR
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
old=$(realpath "$1")
new=$(realpath "$2")
mkdir "$3"
cd "$3"
mkdir base candidate visual
export PYTHONPATH="$here/../../eclipse102${PYTHONPATH:+:$PYTHONPATH}"
export KFG_REPLAY_ORACLE=1 KFG_REPLAY_SPARE=1
unset KFG_REPLAY_PAD KFG_REPLAY_NO_ORACLE
for model in base candidate;do
    src="$old"
    if [[ "$model" == candidate ]];then src="$new";fi
    bash "$src/predictive/compile2.sh" "$PWD/$model"
    bash "$src/predictive/trace_build.sh" "$PWD/$model"
done
python3 "$here/scene.py" "$here/../../eclipse101/market.cpp"
g++ -std=c++17 -O3 -fopenmp scene.cpp -l:libcairo.so.2 -o scene
for hz in 90 60;do
    n=56; speed=.028
    if [[ "$hz" == 60 ]];then n=48;speed=.018;fi
    ./scene "$n" "$speed" 0 "visual/fast$hz.alpha" >"visual/fast$hz.raw"
    for kind in pistol rifle;do python3 "$here/props.py" "visual/fast$hz.raw" visual "$kind" "$hz" "$n";done
    for kind in fast pistol rifle;do
        rate=39
        if [[ "$kind" == rifle ]];then rate=35;fi
        if [[ "$hz" == 60 ]];then rate=30;fi
        key="$kind$hz-$rate"
        for model in base candidate; do
            python3 "$here/../../eclipse102/replay102.py" . "$model" "$key"
        done
        python3 "$here/prop_score.py" "$key" base candidate
        python3 "$here/detail.py" "$key"
    done
done
