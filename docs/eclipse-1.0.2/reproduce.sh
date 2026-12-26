#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Run as a regular user on a Linux workstation with lavapipe.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
work=$(mktemp -d)
echo "Replay and outputs: $work"
cd "$work"
icd=$(find /usr/share/vulkan/icd.d -name 'lvp*.json' -print -quit)
export VK_ICD_FILENAMES=${VK_DRIVER_FILES:-${VK_ICD_FILENAMES:-$icd}}
test -n "$VK_ICD_FILENAMES"
export LP_NUM_THREADS=${LP_NUM_THREADS:-2}
export PYTHONDONTWRITEBYTECODE=1
unset KFG_REPLAY_PAD KFG_REPLAY_HZ KFG_REPLAY_SPARE KFG_REPLAY_PRESENT
ln -s "$repo/tools" tools
ln -s "$repo/docs" docs
checkout_engine() {
    git init -q "$1"
    git -C "$1" fetch -q --depth 1 https://github.com/wavessevaw/GSF_Kedavra.git "$2"
    git -C "$1" checkout --detach -q FETCH_HEAD
    test "$(git -C "$1" rev-parse HEAD)" = "$2"
}
checkout_engine engine 2eb39fe5b29e5dd2c49a7fecbe0425544eb0205e
checkout_engine control-engine 330811c3798687acfc73af4a8d03584d01efeedd
checkout_engine pro-engine 501dbd126ad321862baa6f4fc71fd1433c303e47
checkout_engine lite-engine 885989424d041cae0859bdac1477e7e4e97516a7
for v in 1.0.1 1.0.2; do
    url="https://github.com/wavessevaw/GFG-Extreme/releases/download/v$v-Eclipse"
    zip="GFG-Eclipse-$v.zip"
    curl -fLSs --retry 3 "$url/$zip" -o "$zip"
    curl -fLSs --retry 3 "$url/SHA256SUMS.txt" -o "$zip.sha256"
    sha256sum "$zip" | cmp - "$zip.sha256"
    unzip -p "$zip" GFG-Eclipse/runtime/bin/gamescope >"$v.elf"
done
python3 tools/eclipse101/modules.py 1.0.2.elf "$here/shaders.json" bench
bash "$repo/tools/eclipse102/visual.sh" "$work/1.0.1.elf" "$work/bench" "$work/pan"
python3 "$here/edge.py" "$work/pan"
echo "Results: $work/pan/review"
