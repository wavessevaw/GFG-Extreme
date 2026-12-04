#!/usr/bin/env bash
set -euo pipefail
engine=$(realpath "${1:?engine checkout}")
destination=$(realpath -m "${2:?bench directory}")
root=$(git rev-parse --show-toplevel)
mkdir -p "$destination"
# These four tools use the same embedded modules as the shipping compositor.
for program in kfg_vktest kfg_posttest kfg_bladetest kfg_stacktest; do
    case "$program" in
        kfg_bladetest) sourcefile="$root/tools/blade_native/replay.c" ;;
        kfg_stacktest) sourcefile="$root/tools/audit41/stack.c" ;;
        *) sourcefile="$engine/kedavra/engine/$program.c" ;;
    esac
    "${CC:-cc}" -std=c11 -O2 -I"$engine/kedavra/engine" "$sourcefile" "$engine/kedavra/engine/kfg_vk.c" -lvulkan -lm -o "$destination/$program"
done
