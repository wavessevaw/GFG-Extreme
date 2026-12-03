"""Export the exact shader modules in the Gamescope ELF from its Meson build headers."""
from pathlib import Path
import struct, re, sys
headers, exe, out = map(Path, sys.argv[1:])
binary = exe.read_bytes()
for p in headers.glob("cs_kfg_*.h"):
    words = [int(x,16) for x in re.findall(r"0x[0-9a-fA-F]+", p.read_text())]
    data = struct.pack(f"<{len(words)}I", *words)
    if not words or data not in binary:
        raise ValueError(f"{p} does not match packaged Gamescope")
    (out/(p.stem[3:] + ".spv")).write_bytes(data)
