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
[[ "$version" == 4.1.0-audit.* ]]
: "${KFG_NATIVE_SDL2:?path to native SDL2}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh "$engine/kedavra/gamescope/bundle.sh" "$build" "$work/runtime" "kedavra-$version"
cp -R "$notices" "$work/runtime/share"
mkdir -p "$work/bench"
# These four tools use the same embedded modules as the shipping compositor.
for program in kfg_vktest kfg_posttest kfg_bladetest kfg_stacktest; do
    case "$program" in
        kfg_bladetest) sourcefile="$root/tools/blade_native/replay.c" ;;
        kfg_stacktest) sourcefile="$root/tools/audit41/stack.c" ;;
        *) sourcefile="$engine/kedavra/engine/$program.c" ;;
    esac
    "${CC:-cc}" -std=c11 -O2 -I"$engine/kedavra/engine" "$sourcefile" "$engine/kedavra/engine/kfg_vk.c" -lvulkan -lm -o "$work/bench/$program"
done
python3 tools/audit41/extract.py "$build/src/gamescope.p" "$work/runtime/bin/gamescope" "$work/bench"
bash scripts/build_release.sh "$version" "$work/runtime" "$out" "$work/bench"
