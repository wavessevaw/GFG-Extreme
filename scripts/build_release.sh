#!/usr/bin/env bash
# Build the Decky install zip from the current commit with the KEDAVRA Gamescope runtime.
# Usage: scripts/build_release.sh <version> <gamescope-runtime-dir> <out-dir> [bench-dir]
#   gamescope-runtime-dir: GSF Kedavra's bundled runtime (bin/gamescope, gamescopectl, lib/, VERSION),
#   built by the release workflow from wavessevaw/GSF_Kedavra at the pinned commit.
#   bench-dir: kfg_vktest, kfg_posttest and the SPIR-V shaders (Setup -> Benchmark).
set -euo pipefail
version="$1"; runtime="$2"; out="$3"; bench="${4:-}"
root="$(git rev-parse --show-toplevel)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
# Export only files used on Deck, including the recovery helper, runtime notices and UI.
git -C "$root" archive --prefix=GFG-Extreme/ HEAD -- \
  main.py plugin.json package.json dist direct py_modules third_party_licenses \
  LICENSE.md THIRD_PARTY_NOTICES.md ASSET_PROVENANCE.md README.md README.ru.md \
  docs/img docs/sr-rc1 RESOURCE_OPTIMIZER.md TEST-60HZ.md NATIVE-SR.md | tar -x -C "$work"
p="$work/GFG-Extreme"
mkdir -p "$p/bin"
git -C "$root" show HEAD:tools/kfg_pacing.py > "$p/bin/kfg_pacing.py"
test -f "$runtime/bin/gamescope" || { echo "no gamescope in $runtime" >&2; exit 1; }
if [[ "$version" == 5.0.0-Pro ]]; then
  test "$(cat "$runtime/VERSION")" = "kedavra-$version"
  test -s "$p/direct/libGFGDirect.so" && test -s "$p/py_modules/gfg_plugin/flux_weights.py"
fi
cp -a "$runtime" "$p/runtime"
# Workflow artifacts drop the executable bit: set it back on the binaries and the bundled loader.
chmod 755 "$p"/runtime/bin/* "$p"/runtime/lib/ld-linux*.so* 2>/dev/null || true
if [ -n "$bench" ]; then
  test -f "$bench/kfg_vktest" || { echo "no kfg_vktest in $bench" >&2; exit 1; }
  mkdir -p "$p/bench"
  cp "$bench"/kfg_vktest "$bench"/*.spv "$p/bench/"
  if [ -f "$bench/kfg_posttest" ]; then cp "$bench/kfg_posttest" "$p/bench/"; fi
  if [ -f "$bench/kfg_bladetest" ]; then cp "$bench/kfg_bladetest" "$p/bench/"; fi
  if [[ "$version" == 4.1.0-audit.* || "$version" == 4.1.0-rc.* || "$version" == 4.1.1-dual.* || "$version" == 4.1.0 || "$version" == 4.1.1-blade.* || "$version" == 4.1.0-Pro || "$version" == 4.1.1-Pro || "$version" == 5.0.0-Pro || "$version" == 4.1.2-Pro || "$version" == 4.1.1-Pro.test.* ]]; then cp "$bench/kfg_stacktest" "$p/bench/"; fi
  chmod 755 "$p"/bench/kfg_*test
fi
find "$p" -type d -exec chmod 755 {} +
find "$p" -type f -exec chmod a+r {} +
# Normalize member order and timestamps for reproducible candidate packages.
export TZ=UTC LC_ALL=C
epoch=$(git -C "$root" show -s --format=%ct HEAD)
find "$p" -exec touch -h -d "@$epoch" {} +
name="GFG-Extreme-v${version//./_}.zip"
if [[ "$version" == 5.0.0-Pro ]]; then name="GFG-Extreme-v5_0_0-Pro-r2.zip"; fi
mkdir -p "$out"
(cd "$work" && find GFG-Extreme -print | sort | zip -q -X -y "$name" -@)
if [[ "$version" == 4.1.0-audit.* || "$version" == 4.1.0-rc.* || "$version" == 4.1.1-dual.* || "$version" == 4.1.0 || "$version" == 4.1.1-blade.* || "$version" == 4.1.0-Pro || "$version" == 4.1.1-Pro || "$version" == 5.0.0-Pro || "$version" == 4.1.2-Pro || "$version" == 4.1.1-Pro.test.* ]]; then
  python3 "$root/tools/audit41/validate_zip.py" "$work/$name"
fi
mv "$work/$name" "$out/"
(cd "$out" && sha256sum "$name" > SHA256SUMS.txt && cat SHA256SUMS.txt)
