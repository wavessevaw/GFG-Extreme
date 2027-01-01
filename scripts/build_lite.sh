#!/usr/bin/env bash
set -euo pipefail
runtime="$1"; out="$2"
root="$(git rev-parse --show-toplevel)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
p="$tmp/GFG-Eclipse"
mkdir -p "$p"
cp "$root"/{main.py,plugin.json,package.json,LICENSE.md,THIRD_PARTY_NOTICES.md,ASSET_PROVENANCE.md,README.md,README.ru.md} "$p/"
cp -a "$root"/{dist,third_party_licenses} "$p/"
# Ship exactly the presentation controller. Legacy power code stays in the test tree.
backend=py_modules/gfg_plugin
mkdir -p "$p/$backend"
cp -a "$root/$backend"/{__init__,activity_log,direct,coexist,eclipse,engine_gate,host_sensors,lite_hud,paths,plugin,policy,rates,settings,user_files}.py "$p/$backend/"
cp -a "$root/$backend/kedavra" "$p/$backend/"
mkdir "$p/direct"
cp "$root/direct/"{run,libGFGDirect.so,VK_LAYER_GFG_direct.json} "$p/direct/"
chmod 755 "$p/direct/run"
cp -a "$runtime" "$p/runtime"
find "$p" -type d -name __pycache__ -prune -exec rm -rf {} +
chmod 755 "$p"/runtime/bin/* "$p"/runtime/lib/ld-linux*.so*
find "$p" -type d -exec chmod 755 {} +
find "$p" -type f -exec chmod a+r {} +
export TZ=UTC LC_ALL=C
epoch=$(git -C "$root" show -s --format=%ct HEAD)
find "$p" -exec touch -h -d "@$epoch" {} +
version=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$p/package.json")
[[ "$version" == 3.0.0-direct.1 && $(cat "$p/runtime/VERSION") == "kedavra-$version" ]] || { echo "Expected the matching Eclipse runtime" >&2; exit 1; }
grep -aFq '"interpolation_only":true,"predictive":false,"predictive_version":13,' "$p/runtime/bin/gamescope" || { echo "Expected interpolation-only protocol 13" >&2; exit 1; }
for field in direct_matched direct_motion direct_packets continuum_slots continuum_edges warp_p95_us coverage_enabled vector_real vector_project vector_between vector_hold vector_fallback vector_retimed vector_intent vector_miss; do
    grep -aFq "\"$field\":" "$p/runtime/bin/gamescope" || { echo "Missing Vector counter $field" >&2; exit 1; }
done
name="GFG-Eclipse-$version.zip"
mkdir -p "$out"; out="$(realpath "$out")"
(cd "$tmp" && find GFG-Eclipse -print | sort | zip -q -X -y "$tmp/package.zip" -@)
mv "$tmp/package.zip" "$out/$name"
(cd "$out" && sha256sum "$name" > SHA256SUMS.txt && cat SHA256SUMS.txt)
