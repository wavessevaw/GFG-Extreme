#!/usr/bin/env bash
# Promote a pinned, QA-tested Decky bundle with stable version metadata only.
set -euo pipefail
CONTROL=$(realpath "$1")
OUT=$(realpath -m "$2")
TEMP=$(mktemp -d)
trap 'rm -rf "$TEMP"' EXIT
VERSION=4.1.2-Lite
ZIP=GFG-Extreme-v4_1_2-Lite.zip
echo "fbe08759e3f9b46e8d7468fdf374753a7c43556bb1369f284c26a3e20067923f  $CONTROL" | sha256sum -c -
unzip -q "$CONTROL" -d "$TEMP/input"
INPUT="$TEMP/input/GFG-Extreme"
test "$(cat "$INPUT/runtime/VERSION")" = kedavra-4.1.2-Lite.test.3
cp -a "$INPUT/runtime" "$TEMP/runtime"
printf 'kedavra-%s\n' "$VERSION" > "$TEMP/runtime/VERSION"
model=py_modules/gfg_plugin/data/kng-single.json
if [[ -f "$model" ]]; then
    cmp "$INPUT/$model" "$model"
else
    trap 'rm -f "$model"; rm -rf "$TEMP"' EXIT
    cp "$INPUT/$model" "$model"
fi
GFG_EXPERIMENTAL_KNG=1 python3 -m unittest discover -s tests -p 'test_kng_integration.py'
bash scripts/build_lite.sh "$TEMP/runtime" "$OUT"
unzip -q "$OUT/$ZIP" -d "$TEMP/output"
python3 tools/lite_efficiency/verify_test3.py "$INPUT" "$TEMP/output/GFG-Extreme"
python3 - "$CONTROL" "$OUT/$ZIP" "$VERSION" <<'PYTHON'
import json, sys, zipfile
original, release, version = sys.argv[1:]
with zipfile.ZipFile(original) as a, zipfile.ZipFile(release) as b:
    assert not b.testzip()
    assert len(set(b.namelist())) == len(b.namelist()) == len(a.namelist())
    assert set(a.namelist()) == set(b.namelist())
    root = 'GFG-Extreme/'
    changes = {p[len(root):] for p in a.namelist() if a.read(p) != b.read(p)}
    assert changes == {'package.json','plugin.json','dist/index.js','py_modules/gfg_plugin/paths.py','runtime/VERSION'}, changes
    assert b.read(root+'runtime/VERSION').decode().strip() == 'kedavra-'+version
    assert json.loads(b.read(root+'package.json'))['version'] == version
    assert b.read(root+'py_modules/gfg_plugin/paths.py') == a.read(root+'py_modules/gfg_plugin/paths.py').replace(b'4.1.2-Lite.test.3',version.encode())
    for file in ('package.json','plugin.json','dist/index.js'):
        assert b.read(root+file) == a.read(root+file).replace(b'4.1.2-Lite.test.3',version.encode()).replace(b'Lite 4.1.1:', b'Lite 4.1.2:')
    for p in a.namelist():
        assert (a.getinfo(p).external_attr >> 16) & 0o111 == (b.getinfo(p).external_attr >> 16) & 0o111, p
    print('Validated payload, executable bits and version-only changes', sorted(changes))
PYTHON
(cd "$OUT" && sha256sum -c SHA256SUMS.txt)
