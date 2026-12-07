#!/usr/bin/env bash
set -euo pipefail
runtime="$1"; out="$2"
root="$(git rev-parse --show-toplevel)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
p="$tmp/GFG-Extreme"
mkdir -p "$p"
cp "$root"/{main.py,plugin.json,package.json,LICENSE.md,THIRD_PARTY_NOTICES.md,ASSET_PROVENANCE.md,README.md,README.ru.md} "$p/"
cp -a "$root"/{dist,py_modules,third_party_licenses} "$p/"
cp -a "$runtime" "$p/runtime"
find "$p" -type d -name __pycache__ -prune -exec rm -rf {} +
chmod 755 "$p"/runtime/bin/* "$p"/runtime/lib/ld-linux*.so*
find "$p" -type d -exec chmod 755 {} +
find "$p" -type f -exec chmod a+r {} +
export TZ=UTC LC_ALL=C
epoch=$(git -C "$root" show -s --format=%ct HEAD)
find "$p" -exec touch -h -d "@$epoch" {} +
name=GFG-Extreme-v4_1_1-Lite_RC2-KNG-Experimental.zip
mkdir -p "$out"; out="$(realpath "$out")"
(cd "$tmp" && find GFG-Extreme -print | sort | zip -q -X -y "$out/$name" -@)
(cd "$out" && sha256sum "$name" > SHA256SUMS.txt && cat SHA256SUMS.txt)
