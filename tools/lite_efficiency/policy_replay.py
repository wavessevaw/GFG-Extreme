import json,sys
sys.path.insert(0,sys.argv[1])
from sandbox.release_stress import run_case
rows=[run_case(i,suite) for suite,n in [('fault',64),('clean',32)] for i in range(n)]
print(json.dumps(rows,sort_keys=True))
