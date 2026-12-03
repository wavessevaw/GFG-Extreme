"""Generate the constant phase tables from weights.npy (focus, y-phase, x-phase order)."""
from pathlib import Path
import numpy as np

weights = np.load(Path(__file__).with_name("weights.npy")).reshape(18, 25)
weights = np.delete(weights, 12, axis=1)
print("float bladeFit(int bank, vec4 v0, vec4 v1, vec4 v2, vec4 v3, vec4 v4, vec4 v5) {\n    switch(bank) {")
for bank, row in enumerate(weights):
    terms = []
    for group in range(0, 24, 4):
        coefficients = ",".join(f"{n:.8f}" for n in row[group:group+4])
        terms.append(f"dot(v{group//4},vec4({coefficients}))")
    print(f"    case {bank}: return " + "\n        + ".join(terms) + ";")
print("    }\n    return 0.;\n}")
