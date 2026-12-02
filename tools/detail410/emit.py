"""Emit the same trained phase kernels for GLSL and the CPU parity test."""
import sys
from pathlib import Path
import numpy as np
root, weights = map(Path,sys.argv[1:])
shader=root/"kedavra/shaders/kfg_sr_merge.comp"
reference=root/"kedavra/engine/kfg_posttest.c"
s=shader.read_text()
w=np.load(weights)
def dot_rows(values, indices):
    terms=[]
    for start in range(0,len(indices),4):
        args=",".join(f"v[{idx}]" for idx in indices[start:start+4])
        coeff=",".join(f"{n:.8f}" for n in values[start:start+4])
        terms.append(f"dot(vec4({args}),vec4({coeff}))")
    return "\n            +".join(terms)

cases=[]
core=[y*6+x for y in range(1,5) for x in range(1,5)]
for i,row in enumerate(w.reshape(9,-1)):
    val=dot_rows(row[:36],list(range(36)))
    if len(row)>36:
        val+="+orientation.x*("+dot_rows(row[36:52],core)+")"
        val+="+orientation.y*("+dot_rows(row[52:],core)+")"
    cases.append(f"case {i}: return {val};")
header="float phaseResidual(int phase,float v[36],vec2 orientation) {\n switch(phase){\n"+"\n".join(cases)+"\n } return 0.;\n}\n"

start=s.index("float phaseResidual(")
end=s.index("uint pg21Pack",start)
shader.write_text(s[:start]+header+s[end:])
rows=[]
for row in w.reshape(9,-1):
    if len(row)==36:
        row=np.pad(row,(0,32))
    lines=[",".join(f"{v:.8f}f" for v in row[i:i+8]) for i in range(0,68,8)]
    rows.append("{\n    "+",\n    ".join(lines)+"\n}")
coeff="static const float detail_weights[9][68]={\n"+",\n".join(rows)+"\n};\n"
s=reference.read_text()
start=s.index("static const float detail_weights")
end=s.index("static int phase_reference",start)
reference.write_text(s[:start]+coeff+"\n"+s[end:])
