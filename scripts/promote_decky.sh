#!/usr/bin/env bash
# Promote a pinned, QA-tested Decky bundle with stable version metadata only.
set -euo pipefail
CONTROL=$(realpath "$1")
OUT=$(realpath -m "$2")
TEMP=$(mktemp -d)
trap 'rm -rf "$TEMP"' EXIT
VERSION=4.1.1-Pro
ZIP=GFG-Extreme-v4_1_1-Pro.zip
echo "1edf93d5208f5d7e29d1be7c210303d03554a7ec7fb6620d1959b2cb8d8c9f26  $CONTROL" | sha256sum -c -
unzip -q "$CONTROL" -d "$TEMP/input"
INPUT="$TEMP/input/GFG-Extreme"
test "$(cat "$INPUT/runtime/VERSION")" = kedavra-4.1.1-Pro.test.4
cp -a "$INPUT/runtime" "$TEMP/runtime"
printf 'kedavra-%s\n' "$VERSION" > "$TEMP/runtime/VERSION"

bash scripts/build_release.sh "$VERSION" "$TEMP/runtime" "$OUT" "$INPUT/bench"
python3 tools/audit41/validate_zip.py "$OUT/$ZIP" "$CONTROL"
python3 - "$CONTROL" "$OUT/$ZIP" "$VERSION" <<'PYTHON'
import json, sys, zipfile
original, release, version = sys.argv[1:]
with zipfile.ZipFile(original) as a, zipfile.ZipFile(release) as b:
    assert not b.testzip()
    assert len(set(b.namelist())) == len(b.namelist()) == len(a.namelist())
    assert set(a.namelist()) == set(b.namelist())
    root = 'GFG-Extreme/'
    changes = {p[len(root):] for p in a.namelist() if a.read(p) != b.read(p)}
    assert changes == {'package.json','plugin.json','py_modules/gfg_plugin/paths.py','runtime/VERSION'}, changes
    assert b.read(root+'runtime/VERSION').decode().strip() == 'kedavra-'+version
    assert json.loads(b.read(root+'package.json'))['version'] == version
    assert b.read(root+'py_modules/gfg_plugin/paths.py') == a.read(root+'py_modules/gfg_plugin/paths.py').replace(b'4.1.1-Pro.test.4',version.encode())
    for file in ('package.json','plugin.json'):
        assert b.read(root+file) == a.read(root+file).replace(b'4.1.1-Pro.test.4',version.encode()).replace(b'Pro 4.1.0:', b'Pro 4.1.1:')
    for p in a.namelist():
        assert (a.getinfo(p).external_attr >> 16) & 0o111 == (b.getinfo(p).external_attr >> 16) & 0o111, p
    print('Validated payload, executable bits and version-only changes', sorted(changes))
PYTHON
(cd "$OUT" && sha256sum -c SHA256SUMS.txt)
