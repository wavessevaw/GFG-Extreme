"""Extract precisely the independently calibrated single network into the
package. No online model fetch or training on the user's device."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"py_modules"))
from gfg_plugin.kng_runtime import SingleRisk,MODEL_PATH
source,cal=map(Path,sys.argv[1:3])
d=json.loads(source.read_text())
assert d["schema"]==3 and len(d["models"])==3
d["models"]=d["models"][:1]
d["calibration"]=json.loads(cal.read_text())
d["provenance"]={"train_run":47779803262,"calibration_run":47788823515,
                 "controller_run":47797422464,"configuration":"single_23"}
MODEL_PATH.parent.mkdir(parents=True,exist_ok=True)
MODEL_PATH.write_text(json.dumps(d,separators=(",",":"))+"\n")
model=SingleRisk.load(MODEL_PATH)
assert len(model.models)==1
print("KNG packaged",MODEL_PATH.stat().st_size,"bytes; one network")
