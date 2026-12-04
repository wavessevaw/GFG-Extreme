#!/usr/bin/env bash
# Package the audit from the patched Meson build, a native SDL runtime and license notices.
set -euo pipefail
engine=$(realpath "${1:?GSF_Kedavra checkout}")
build=$(realpath "${2:?patched Gamescope Meson build directory}")
notices=$(realpath "${3:?runtime share directory with licenses}")
out=$(realpath -m "${4:?output directory}")
root=$(git rev-parse --show-toplevel)
cd "$root"
version=$(python3 -c 'import json; print(json.load(open("package.json"))["version"])')
[[ "$version" == 4.1.0-audit.* || "$version" == 4.1.0-unified.* ]]
: "${KFG_NATIVE_SDL2:?path to native SDL2}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh "$engine/kedavra/gamescope/bundle.sh" "$build" "$work/runtime" "kedavra-$version"
cp -R "$notices" "$work/runtime/share"
mkdir -p "$work/bench"
bash tools/audit41/build_bench.sh "$engine" "$work/bench"
python3 tools/audit41/extract.py "$build/src/gamescope.p" "$work/runtime/bin/gamescope" "$work/bench"
bash scripts/build_release.sh "$version" "$work/runtime" "$out" "$work/bench"
