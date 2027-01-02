#!/usr/bin/env bash
set -euo pipefail
runtime="$1"; out="$2"
root="$(git rev-parse --show-toplevel)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
p="$tmp/GFG-Extreme"
mkdir -p "$p"
cp "$root"/{main.py,plugin.json,package.json,LICENSE.md,THIRD_PARTY_NOTICES.md,ASSET_PROVENANCE.md,README.md,README.ru.md} "$p/"
cp -a "$root"/{dist,direct,py_modules,third_party_licenses} "$p/"
cp -a "$runtime" "$p/runtime"
find "$p" -type d -name __pycache__ -prune -exec rm -rf {} +
chmod 755 "$p"/runtime/bin/* "$p"/runtime/lib/ld-linux*.so*
find "$p" -type d -exec chmod 755 {} +
find "$p" -type f -exec chmod a+r {} +
export TZ=UTC LC_ALL=C
epoch=$(git -C "$root" show -s --format=%ct HEAD)
find "$p" -exec touch -h -d "@$epoch" {} +
version=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$p/package.json")
if [[ "$version" == 4.1.2-Lite.test.3 || "$version" == 4.1.2-Lite || "$version" == 5.0.0-Lite ]]; then
    [[ $(cat "$p/runtime/VERSION") == "kedavra-$version" ]] || { echo "Expected the matching Lite runtime" >&2; exit 1; }
    (cd "$p" && echo '90fefab92eeba4ace03d326b9eaf53682b4adbaec4bcaf350d9d4a25186ec59d  py_modules/gfg_plugin/data/kng-single.json' | sha256sum -c -)
fi
name="GFG-Extreme-v${version//./_}.zip"
if [[ "$version" == 5.0.0-Lite ]]; then name="GFG-Extreme-v5_0_0-Lite-r2.zip"; fi
mkdir -p "$out"; out="$(realpath "$out")"
(cd "$tmp" && find GFG-Extreme -print | sort | zip -q -X -y "$tmp/package.zip" -@)
mv "$tmp/package.zip" "$out/$name"
(cd "$out" && sha256sum "$name" > SHA256SUMS.txt && cat SHA256SUMS.txt)
