"""Recover only hash-pinned Test 2 SPIR-V modules from the reference Gamescope ELF."""
from pathlib import Path
import hashlib
import sys

binary = Path(sys.argv[1]).read_bytes()
out = Path(sys.argv[2])
out.mkdir(exist_ok=True)
known = {
  "kfg_copy.spv": [
    1924,
    "0243aa14572874d5a56459b612be02d8251876843aa6597be72d429233e5acd0"
  ],
  "kfg_me.spv": [
    33740,
    "e11a8c0f1f44c3c3eb5c4a834bc4a853b914b710be7f5e0c0b0b01bf8140f446"
  ],
  "kfg_reduce.spv": [
    8624,
    "8613fbde3e59a6ea6dcf90ac0422cf40265e70a630422ff956d8bf538935c7f5"
  ],
  "kfg_select.spv": [
    32568,
    "c43d90ec7ac7466ecd5921b67b4f86ee3323ddca15e717fd436823c52a5ed209"
  ],
  "kfg_stats.spv": [
    29036,
    "3b1fb70ae3bf3359fddc6029d023885b1be63cd387e634967f5736b57318cfa1"
  ],
  "kfg_warp.spv": [
    38932,
    "0fc28523cb171e64042680f6a539adf7c80066bbd599aee034dde90dc0de05cf"
  ]
}
ptr = 0
while known:
    ptr = binary.find(bytes.fromhex("03022307"),ptr)
    assert ptr >= 0, known
    for name,(length,digest) in list(known.items()):
        module = binary[ptr:ptr+length]
        if hashlib.sha256(module).hexdigest()==digest:
            (out/name).write_bytes(module)
            del known[name]
            break
    ptr += 4
