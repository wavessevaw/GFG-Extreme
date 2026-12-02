"""Install compiled SPIR-V into a private copy of the exact 4.0.3 runtime."""
from pathlib import Path
import struct
import hashlib
import sys

binary, baseline, module, bench_out = map(Path, sys.argv[1:])
blob = binary.read_bytes()
assert hashlib.sha256(blob).hexdigest()=="df25ade5b3e4d1401d1ac28ad714d087ee6420dc9ab648663e1d55bc3b4acdea"
reference = bytearray(baseline.read_bytes())
reference[4:8] = struct.pack("<I",0x10000)  # Gamescope targets Vulkan 1.0.
assert blob.count(reference)==1
code = module.read_bytes()
assert code[:8]==reference[:8]
# The linker embedded a fixed-size shader array. A debug source-extension
# string keeps its byte length without adding executable instructions.
offset = 20
while True:
    word, = struct.unpack_from("<I",code,offset)
    if word & 65535 not in (17,10,11,14,15,16,3,4): break
    offset += 4*(word>>16)
gap = len(reference)-len(code)
assert 8<=gap<=65535*4 and gap%4==0
padding = struct.pack("<I",((gap//4)<<16)|4)+b" "*(gap-5)+b"\0"
embedded = code[:offset]+padding+code[offset:]
binary.write_bytes(blob.replace(reference,embedded))
bench_out.write_bytes(embedded)
