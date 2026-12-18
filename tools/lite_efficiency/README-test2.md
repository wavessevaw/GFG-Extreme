# GFG Extreme 4.1.2 Lite Test 2

Decky plugin update from `fa077dd00130aa91c9567a1ac742a07b4e08b7db`. Keeps the exact Gamescope runtime from Lite Test 1 (GSF_Kedavra `d246f15870275c3ea6b94746b00948bf7b654d92`) and its single KNG network. No new firmware, controls, dependencies or shader changes. An active Test 1 engine satisfies the new plugin's readiness gate.

## Reproduce from a fresh Test 2 checkout

On Linux with Python 3.12+, Node 22, zip, unzip, and the loader dependencies listed in `.github/workflows/lite-light-decky.yml`, run from the project root. Use a fresh temporary directory and a checkout with the baseline QA commit available.

```bash
set -euo pipefail
tmp=$(mktemp -d)
git show bb35ebc3a98438f40ba3b080bb13df14fc8e538a:test-builds/GFG-Extreme-v4_1_2-Lite_test_1.zip > "$tmp/reference.zip"
echo "79a73139e83b178e56bef2c0442f86c0a5b2edf0299cf974f957d39a11a91bea  $tmp/reference.zip" | sha256sum -c -
unzip -q "$tmp/reference.zip" -d "$tmp/base"
ref="$tmp/base/GFG-Extreme"
cp "$ref/py_modules/gfg_plugin/data/kng-single.json" py_modules/gfg_plugin/data/
npm ci
npm run build
bash scripts/build_lite.sh "$ref/runtime" "$tmp/out"
unzip -q "$tmp"/out/*.zip -d "$tmp/final"
python3 tools/lite_efficiency/verify_test2.py "$ref" "$tmp/final/GFG-Extreme"
for package in "$ref" "$tmp/final/GFG-Extreme" "$ref"; do
  for probe in control_io hud_load hud_exact replay; do
    GFG_EXPERIMENTAL_KNG=1 python3 "tools/lite_efficiency/$probe.py" "$package"
  done
done
```

Compare digests between runs. CPU time measures individual operations on the test host. The manifest probe counts file opens with a Python audit hook. The panel probe counts compact JSON bytes before transport framing. Neither measures game FPS, energy, or physical disk traffic. The optional Vulkan benchmark uses synthetic 1280×800 sequences and is independent of the package.
