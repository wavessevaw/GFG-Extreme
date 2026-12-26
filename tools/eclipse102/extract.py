# SPDX-License-Identifier: GPL-3.0-or-later
"""Locate the requested shader binaries matching the recorded lengths and hashes."""
from hashlib import sha256
from pathlib import Path
import json
import sys

def extract(elf, manifest, out):
    blob=Path(elf).read_bytes()
    out.mkdir(exist_ok=True,parents=True)
    records=json.loads(Path(manifest).read_text())
    assert set(records)>={'kfg_'+s+'.spv' for s in ('me','copy','stats','warp','select','reduce')}
    for name,(length,digest) in records.items():
        assert Path(name).name==name and name.startswith("kfg_") and name.endswith(".spv")
        idx=blob.find(b'\x03\x02\x23\x07')
        while idx>=0:
            data=blob[idx:idx+length]
            if sha256(data).hexdigest()==digest:
                (out/name).write_bytes(data)
                break
            idx=blob.find(b'\x03\x02\x23\x07',idx+4)
        else:
            raise SystemExit('Missing or changed embedded shader '+name)
if __name__=='__main__':
    extract(sys.argv[1],sys.argv[2],Path(sys.argv[3]))
