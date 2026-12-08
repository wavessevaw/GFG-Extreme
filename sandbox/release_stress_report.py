"""Aggregate all stress shards and paired clean results, fail closed."""
import json
from pathlib import Path
from statistics import mean
root=Path("stress-evidence")
def collect(prefix,total):
    files=sorted(root.glob(prefix+"-*/"+prefix+"-*.json"))
    assert len(files)==8,(prefix,files)
    rows={};errors=[];attempts=0
    for f in files:
        d=json.loads(f.read_text());attempts+=d["expected"]
        errors.extend(d["failures"])
        for r in d["rows"]:
            assert r["id"] not in rows
            rows[r["id"]]=r
    assert attempts==total and len(rows)+len(errors)==total,(prefix,attempts,len(rows),len(errors))
    assert set(rows)|{e["id"] for e in errors}==set(range(total)),prefix
    return rows,errors
fault,fe=collect("fault",4096)
candidate,ce=collect("candidate",1024)
reference,re=collect("reference",1024)
paired=[]
for i in sorted(candidate.keys()&reference.keys()):
    a,b=candidate[i],reference[i]
    paired.append({"id":i,"mode":a["mode"],"hz":a["hz"],"energy_delta":a["energy"]-b["energy"],"native_delta":a["native"]-b["native"],"bad_delta":a["bad"]-b["bad"],"writes_delta":a["writes"]-b["writes"]})
groups={}
for mode in ("battery","autopilot","balanced","quality"):
    for hz in (60,90):
        subset=[r for r in paired if r["mode"]==mode and r["hz"]==hz]
        ids=[r["id"] for r in subset]
        if not subset:continue
        groups[f"{mode}-{hz}"]={"pairs":len(subset),"energy_change_pct":100*sum(r["energy_delta"] for r in subset)/sum(reference[i]["energy"] for i in ids),"native_change_pct":100*sum(r["native_delta"] for r in subset)/sum(reference[i]["native"] for i in ids),"mean_bad_ticks_delta":mean(r["bad_delta"] for r in subset),"worst_bad_ticks_delta":max(r["bad_delta"] for r in subset),"mean_writes_delta":mean(r["writes_delta"] for r in subset)}
out={"fault_passed":len(fault),"fault_failed":len(fe),"candidate_passed":len(candidate),"reference_passed":len(reference),"paired":len(paired),"ticks":sum(x["ticks"] for group in (fault,candidate,reference) for x in group.values()),"terminal_ack_cases":sum(x.get("terminal_ack_ticks",0)>0 for group in (fault,candidate,reference) for x in group.values()),"max_terminal_ack_ticks":max((x.get("terminal_ack_ticks",0) for group in (fault,candidate,reference) for x in group.values()),default=0),"groups":groups,"failures":{"fault":fe,"candidate":ce,"reference":re}}
Path("stress-summary.json").write_text(json.dumps(out,indent=2))
print(json.dumps({**out,"failures":{k:v[:10] for k,v in out["failures"].items()}},indent=2))
# No missing scenario, safety error or severe aggregate clean regression.
assert not(fe or ce or re), "stress invariant failed; inspect evidence"
assert len(paired)==1024
for k,g in groups.items():
    assert g["native_change_pct"]>=-2. and g["energy_change_pct"]<=3. and g["mean_bad_ticks_delta"]<=5.,(k,g)
