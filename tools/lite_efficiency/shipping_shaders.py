"""Extract the six Lite shader modules from a Gamescope ELF with local shader symbols."""
import re
import struct
import subprocess
import sys
from pathlib import Path

binary, output = map(Path, sys.argv[1:])
data = binary.read_bytes()
sections = subprocess.check_output(["readelf", "-WS", binary], text=True)
rodata = re.search(r"\s\.rodata\s+PROGBITS\s+(\w+)\s+(\w+)", sections)
delta = int(rodata[2], 16) - int(rodata[1], 16)
symbols = subprocess.check_output(["nm", "-S", binary], text=True)
names = set()
output.mkdir(parents=True, exist_ok=True)
for addr, size, name in re.findall(r"(?m)^([0-9a-f]+) ([0-9a-f]+) r _ZL\d+cs_(kfg_\w+)$", symbols):
    start = int(addr, 16) + delta
    shader = data[start:start+int(size, 16)]
    assert len(shader) == int(size, 16) and shader[:4] == struct.pack("<I", 0x07230203)
    (output / (name + ".spv")).write_bytes(shader)
    names.add(name)
assert names == {"kfg_copy", "kfg_me", "kfg_reduce", "kfg_select", "kfg_stats", "kfg_warp"}, names
