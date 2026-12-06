import json
from pathlib import Path
from statistics import fmean

builds={b:json.loads(Path(f"evidence/build{b}.json").read_text()) for b in (7,11,13,18)}
keys=("kind","mode","case","seed","onset","duration")
def key(r):
    return tuple(r[k] for k in keys)
assert len({len(v) for v in builds.values()})==1
assert all([key(r) for r in v]==[key(r) for r in builds[7]] for v in builds.values())
summary={}
for kind in ("fixed","service"):
    for case in sorted({r["case"] for r in builds[7] if r["kind"]==kind}):
        rows={}
        for b,v in builds.items():
            s=[r for r in v if r["kind"]==kind and r["case"]==case]
            rows[b]={k:round(fmean(r[k] for r in s),5) for k in ("bad_s","post_bad_s","max_bad_s","up_count","unsolicited","stale_up","peak_tdp","model_wh","fps","writes")}
            rows[b]["n"]=len(s)
        print("COMPARE",kind,case,json.dumps(rows,separators=(",",":")))
        summary[kind+":"+case]=rows
for b in (11,13,18):
    changed=[(a,c) for a,c in zip(builds[7],builds[b]) if a["trace_sha256"]!=c["trace_sha256"]]
    print("DELTA",b,"changed trajectories",len(changed),"worse bad_s",sum(c["bad_s"]>a["bad_s"] for a,c in changed),"better bad_s",sum(c["bad_s"]<a["bad_s"] for a,c in changed))
    for k in ("fixed","service"):
        pairs=[(a,c) for a,c in changed if a["kind"]==k]
        worst=sorted(pairs,key=lambda p:p[1]["bad_s"]-p[0]["bad_s"],reverse=True)[:3]
        print("WORST",b,k,json.dumps([dict(case=c["case"],mode=c["mode"],onset=c["onset"],duration=c["duration"],seed=c["seed"],bad_before=a["bad_s"],bad_after=c["bad_s"]) for a,c in worst]))
Path("evidence/summary.json").write_text(json.dumps(summary,indent=2))
