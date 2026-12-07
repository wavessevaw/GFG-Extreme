"""Complete factorial report. Do not select or tune a winner on holdout.
Report energy/performance tradeoffs, worst cases, and paired main effects.
"""
import argparse,json,math
from pathlib import Path
from statistics import fmean

def compare(a,b):
    assert [(x["seed"],x["mode"],x["kind"]) for x in a]==[(x["seed"],x["mode"],x["kind"]) for x in b]
    d=[x["bad_s"]-y["bad_s"] for x,y in zip(a,b)]
    return dict(n=len(a),better=sum(x<0 for x in d),worse=sum(x>0 for x in d),
        worst_bad=max(d),delta_bad=fmean(d),
        delta_max_bad=fmean(x["max_bad_s"]-y["max_bad_s"] for x,y in zip(a,b)),
        delta_deficit=fmean(x["deficit"]-y["deficit"] for x,y in zip(a,b)),
        delta_wh=fmean(x["model_wh"]-y["model_wh"] for x,y in zip(a,b)),
        energy_percent=100*(sum(x["model_wh"] for x in a)/sum(y["model_wh"] for y in b)-1),
        frame_percent=100*(sum(x["frames"] for x in a)/sum(y["frames"] for y in b)-1),
        joules_per_frame_percent=100*((sum(x["model_wh"] for x in a)/sum(x["frames"] for x in a))/
            (sum(y["model_wh"] for y in b)/sum(y["frames"] for y in b))-1),
        delta_reserve_ws=fmean(x["reserve_ws"]-y["reserve_ws"] for x,y in zip(a,b)),
        delta_light_ws=fmean(x["light_tdp_ws"]-y["light_tdp_ws"] for x,y in zip(a,b)),
        delta_writes=fmean(x["writes"]-y["writes"] for x,y in zip(a,b)),
        model_evaluations=sum(x["counts"].get("model_evaluations",0) for x in a))

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    arms={}
    for f in a.out.rglob("p14-arm-*.json"):
        name=f.stem[len("p14-arm-"):]
        assert name not in arms
        arms[name]=json.loads(f.read_text())
    assert len(arms)==52,(len(arms),sorted(arms))
    n=len(arms["legacy"]);assert n==2600,n
    report={}
    for partition in ("development","fresh"):
        part={k:[x for x in v if (x["seed"]>=960000)==(partition=="fresh")] for k,v in arms.items()}
        base=part["legacy"];p11=part["phase11"];p13=part["phase13_native"]
        summary={k:dict(legacy=compare(v,base),phase11=compare(v,p11),phase13_native=compare(v,p13))
                 for k,v in part.items() if k!="legacy"}
        # Flag-zero controls must match unmodified compact policy exactly.
        for mode,reference in (("native","phase13_native"),("ensemble","phase13_ensemble")):
            got=part[mode+"_00"];ref=part[reference]
            assert all(x["bad_s"]==y["bad_s"] and x["model_wh"]==y["model_wh"] and x["writes"]==y["writes"] for x,y in zip(got,ref)),mode
        effects={}
        for mode in ("native","single","ensemble"):
            effects[mode]={}
            for bit,name in ((1,"fast_descent"),(2,"wait_guard"),(4,"release_recovery"),(8,"persistent_context")):
                on=[];off=[]
                for flags in range(16):
                    if flags&bit:continue
                    on+=part[f"{mode}_{flags|bit:02d}"];off+=part[f"{mode}_{flags:02d}"]
                effects[mode][name]=compare(on,off)
        # Compare NN treatment at each fixed non-neural configuration.
        nn_effects={f"{mode}_{flags:02d}":compare(part[f"{mode}_{flags:02d}"],part[f"native_{flags:02d}"])
                    for mode in ("single","ensemble") for flags in range(16)}
        families={}
        for k,v in part.items():
            families[k]={c:compare([x for x in v if x["cause"]==c],[x for x in base if x["cause"]==c])
                         for c in sorted({x["cause"] for x in base})}
        # Pareto set is descriptive, not selection. Include worst-case
        # regression so average energy cannot conceal pathological behavior.
        candidates=[k for k in summary if k.startswith(("native_","single_","ensemble_"))]
        def vector(k):
            d=summary[k]["legacy"]
            return d["delta_wh"],d["delta_bad"],d["worst_bad"],d["delta_writes"]
        pareto=[k for k in candidates if not any(all(a<=b for a,b in zip(vector(j),vector(k))) and
                 any(a<b for a,b in zip(vector(j),vector(k))) for j in candidates if j!=k)]
        worst={}
        for k in candidates:
            q=sorted(zip(part[k],p11),key=lambda p:p[0]["bad_s"]-p[1]["bad_s"],reverse=True)[:3]
            worst[k]=[dict(seed=x["seed"],mode=x["mode"],cause=x["cause"],before=y["bad_s"],after=x["bad_s"],actions=x["actions"]) for x,y in q]
        report[partition]=dict(summary=summary,main_effects=effects,neural_effects=nn_effects,
                               families=families,pareto=pareto,worst_vs_phase11=worst)
        print("P14_PARETO",partition,json.dumps({k:summary[k] for k in pareto}),flush=True)
        print("P14_EFFECTS",partition,json.dumps(effects),flush=True)
        print("P14_ALL",partition,json.dumps({k:{'legacy':v['legacy'],'phase11':v['phase11']} for k,v in summary.items()}),flush=True)
    (a.out/"phase14-summary.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__":main()
