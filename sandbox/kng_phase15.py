"""Phase 15 full adaptive-factor experiment, all arms evaluated independently.
Fresh cases are disjoint seeds, not hardware observations.
"""
import argparse,json
from pathlib import Path
from sandbox.kng_phase14 import independent,replay,cases,compact_result
from gfg_plugin.kng_controller_energy import arm as fixed_arm
from gfg_plugin.kng_controller_adaptive_energy import adaptive_arm
from gfg_plugin.kng_controller_context_risk import ContextRiskController
from gfg_plugin.kng_controller_compact import CompactController
from gfg_plugin.kng_risk import RiskEnsemble
from sandbox.kng_single_risk import SingleRisk

def all_cases():
    yield from cases()
    for kind,start,n in (("stress",970000,50),("energy",980000,80),
                        ("reserve",990000,40),("trust",1000000,30)):
        for seed in range(start,start+n):
            for mode in ("battery","autopilot"):yield seed,mode,kind

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--shard",type=int,required=True)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    full=RiskEnsemble.load(a.out/"risk-model.json")
    single=SingleRisk.load(a.out/"risk-model.json",a.out/"risk-single-calibration.json")
    if a.shard==-1:
        configs=[("legacy",None,None),("phase11",ContextRiskController,full),
                 ("phase13_native",CompactController,None),("phase13_single",CompactController,single)]
    elif a.shard==-2:
        configs=[("fixed_native_07",fixed_arm(7),None),("fixed_single_07",fixed_arm(7),single),
                 ("fixed_native_10",fixed_arm(10),None),("fixed_ensemble_07",fixed_arm(7),full)]
    else:
        all_arms=[(f"{name}_{flags:02d}",adaptive_arm(flags),model)
                  for name,model in (("native",None),("single",single),("ensemble",full)) for flags in range(32)]
        configs=all_arms[a.shard*4:(a.shard+1)*4]
        assert len(configs)==4
    for name,controller,model in configs:
        rows=[]
        for seed,mode,kind in all_cases():
            r=replay(seed,mode,kind) if controller is None else independent(seed,mode,kind,model,controller)
            rows.append(compact_result(r))
        (a.out/f"p15-arm-{name}.json").write_text(json.dumps(rows,separators=(",",":")))
        print("P15_ARM",name,len(rows),flush=True)

if __name__=="__main__":main()
