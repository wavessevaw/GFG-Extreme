"""Instrument the stock kfg_vktest timing loop and run A/B/A with one Vulkan harness.

Usage: python3 fg_timestamps.py ENGINE_DIR BASELINE_SPV CANDIDATE_SPV EVIDENCE_DIR
CC, CFLAGS and LDFLAGS support a non-system Vulkan SDK. The engine sources are read-only.
"""
import csv
import json
import os
import shlex
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

engine, baseline, candidate, output = map(lambda p: Path(p).resolve(), sys.argv[1:])
output.mkdir(parents=True, exist_ok=True)
src = engine / "kedavra/engine"
text = (src / "kfg_vktest.c").read_text()
anchor = "npass = n;"
assert text.count(anchor) == 1
text = text.replace(anchor, anchor + """
            double analysis_ns = 0, generated_ns = 0;
            for (uint32_t i = 0; i < n; ++i)
                if (i < pa.n) analysis_ns += t[i]; else generated_ns += t[i];
            printf("PAIR_NS,%.0f,%.0f\\n", analysis_ns, generated_ns);""")
with tempfile.TemporaryDirectory() as work:
    tmp = Path(work)
    source = tmp / "bench.c"
    source.write_text(text)
    exe = tmp / "bench"
    subprocess.run([os.getenv("CC", "cc"), "-std=c11", "-O2", *shlex.split(os.getenv("CFLAGS", "")),
                    "-I", str(src), str(source), str(src / "kfg_vk.c"), *shlex.split(os.getenv("LDFLAGS","")),
                    "-lvulkan", "-lm", "-o", str(exe)], check=True)
    rows = []
    for size in ("1024x640", "1280x800"):
        for label, spv in (("A1", baseline), ("B", candidate), ("A2", baseline)):
            result = subprocess.run([str(exe), "--spv", str(spv), "--size", size, "--scaled", "--scene", "pan",
                                     "--bench", "61", "--json", str(output / f"{size}-{label}.json")],
                                    check=True, capture_output=True, text=True)
            pairs = [line.split(",")[1:] for line in result.stdout.splitlines() if line.startswith("PAIR_NS,")]
            assert len(pairs) == 61
            with (output / f"{size}-{label}.csv").open("w") as f:
                writer = csv.writer(f)
                writer.writerow(["analysis_ns","two_warps_ns"])
                writer.writerows(pairs)
            times = sorted((int(a) + int(b)) / 1e6 for a,b in pairs)
            rows.append(dict(size=size,run=label,median_ms=statistics.median(times),p95_ms=times[57],p99_ms=times[60]))
            print(rows[-1],flush=True)
    (output / "summary.json").write_text(json.dumps(rows,indent=2)+"\n")
