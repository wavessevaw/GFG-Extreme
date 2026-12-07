"""Paired factorial effects, full metrics, per-family and tail behavior."""
import argparse,json
from pathlib import Path
from sandbox.kng_phase14_report import compare

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    arms={}
    for f in a.out.rglob("p15-arm-*.json"):
        name=f.stem[len("p15-arm-"):]
        assert name not in arms
        arms[name]=json.loads(f.read_text())
    assert len(arms)==104,(len(arms),sorted(arms))
    assert len(arms["legacy"])==3000
    report={}
    for partition in ("development","fresh"):
        part={k:[x for x in v if (x["seed"]>=970000)==(partition=="fresh")] for k,v in arms.items()}
        base=part["legacy"];p11=part["phase11"];p13=part["phase13_native"]
        summary={k:dict(legacy=compare(v,base),phase11=compare(v,p11),phase13_native=compare(v,p13))
                 for k,v in part.items() if k!="legacy"}
        for mode,reference in (("native","phase13_native"),("single","phase13_single")):
            got=part[mode+"_00"];ref=part[reference]
            assert all(x["bad_s"]==y["bad_s"] and x["model_wh"]==y["model_wh"] and x["writes"]==y["writes"] for x,y in zip(got,ref)),mode
        effects={}
        for mode in ("native","single","ensemble"):
            effects[mode]={}
            for bit,name in ((1,"dynamic_descent"),(2,"dynamic_wait"),(4,"dynamic_recovery"),(8,"dynamic_context"),(16,"deficit_release")):
                on=[];off=[]
                for flags in range(32):
                    if flags&bit:continue
                    on+=part[f"{mode}_{flags|bit:02d}"];off+=part[f"{mode}_{flags:02d}"]
                effects[mode][name]=compare(on,off)
        nn_effects={f"{mode}_{flags:02d}":compare(part[f"{mode}_{flags:02d}"],part[f"native_{flags:02d}"])
                    for mode in ("single","ensemble") for flags in range(32)}
        candidates=[k for k in summary if k.startswith(("native_","single_","ensemble_"))]
        def vector(k):
            d=summary[k]["legacy"]
            return d["delta_wh"],d["delta_bad"],d["worst_bad"],d["delta_writes"]
        pareto=[k for k in candidates if not any(all(a<=b for a,b in zip(vector(j),vector(k))) and
                 any(a<b for a,b in zip(vector(j),vector(k))) for j in candidates if j!=k)]
        family={k:{c:compare([x for x in v if x["cause"]==c],[x for x in base if x["cause"]==c])
                     for c in sorted({x["cause"] for x in base})} for k,v in part.items() if k!="legacy"}
        counts={k:{s:sum(x["counts"].get(s,0) for x in v) for s in
                 ("deficit-release","deficit_accepted","deficit-rollback","context_rehabilitation","debt-release","nonbinding_defer","model_evaluations")}
                 for k,v in part.items()}
        worst={}
        for k in candidates:
            q=sorted(zip(part[k],p11),key=lambda p:p[0]["bad_s"]-p[1]["bad_s"],reverse=True)[:3]
            worst[k]=[dict(seed=x["seed"],mode=x["mode"],cause=x["cause"],before=y["bad_s"],after=x["bad_s"],actions=x["actions"]) for x,y in q]
        report[partition]=dict(summary=summary,main_effects=effects,neural_effects=nn_effects,
            families=family,pareto=pareto,counts=counts,worst_vs_phase11=worst)
        print("P15_EFFECTS",partition,json.dumps(effects),flush=True)
        print("P15_ALL",partition,json.dumps({k:dict(legacy=v["legacy"],phase11=v["phase11"],counts=counts[k]) for k,v in summary.items()}),flush=True)
    (a.out/"phase15-summary.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__":main()
