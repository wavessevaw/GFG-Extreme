"""Seeded full-Service maintenance stress tests. Virtual Deck, not hardware.

Fault suite: 4096 trajectories, 8 fault families x 4 modes x 2 displays x 64 seeds.
Clean suite: 1024 trajectories per candidate/reference, same workload and seed.
Every case is independent (new Service, power actuator, engine and profile book).
"""
import argparse
import collections
import json
import math
import os
import random
from pathlib import Path
from unittest.mock import patch

os.environ["GFG_EXPERIMENTAL_KNG"]="1"
os.environ["GFG_EXPERIMENTAL_HPCG"]="0"
from sandbox.run import make_rig
from sandbox.vdeck import VGame

MODES=("battery","autopilot","balanced","quality")
FAULTS=("stale","corrupt","restart","suspend","charger","switch","manual","counter")
def run_case(i,suite):
    if suite=="fault":
        fault=FAULTS[i%8]
        mode=MODES[(i//8)%4]
        hz=(60,90)[(i//32)%2]
        seed=i//64
    else:
        fault="none"
        mode=MODES[i%4]
        hz=(60,90)[(i//4)%2]
        seed=i//8
    rng=random.Random(920041+seed*179+i%64)
    fps=rng.uniform(38,120)
    user=rng.choice((11.,12.,13.,14.,15.))
    # Deterministic piecewise load changes, CPU- and GPU-limited cases.
    load=[rng.uniform(.65,1.3) for _ in range(9)]
    cpu=rng.choice((45.,65.,100.,200.))
    def workload(t):
        return load[min(len(load)-1,max(0,int((t-1000)//35)))]
    game=VGame("stress",fps,load=workload,noise=rng.uniform(0,.035),seed=seed+1,cpu_fps=cpu)
    r=make_rig(game,objective=mode,refresh=hz,user_tdp=user,ambient=rng.uniform(15,35),battery=rng.uniform(12,95))
    r.service.journal=None
    # The injected virtual hardware is deterministic; its counter telemetry
    # intentionally does not model every native compositor fault.
    result={"id":i,"mode":mode,"hz":hz,"fault":fault,"ticks":0,"energy":0.,"native":0.,"output":0.,"bad":0,"valid":0,"writes":0,"terminal_ack_ticks":0}
    def require(ok,label):
        if not ok: raise AssertionError(f"{label}: tick={result['ticks']} tdp={r.power.tdp} owned={r.power.owned} policy={r.service.snapshot.get('policy')} governor={r.service.snapshot.get('governor')}")
    def step(n,mutator=None,measure=True):
        for j in range(n):
            r.engine.step()
            r.sensors.step()
            if mutator:
                status=r.engine.status()
                with patch.object(r.service.ctl,"status",return_value=mutator(status,j)):
                    snap=r.service.tick()
            else:
                snap=r.service.tick()
            result["ticks"]+=1
            r.clock.t+=1
            require(math.isfinite(r.power.tdp) and r.power.minimum-.01<=r.power.tdp<=user+.01,"actuator bounds")
            if r.power.owned:
                require(abs(r.power.tdp-r.power.expected)<.01,"ownership mismatch")
            live=snap.get("live") or {}
            out,real=live.get("fps"),live.get("real")
            for val in (out,real):
                require(val is None or math.isfinite(val) and val>=0,"invalid FPS")
            if measure and suite=="clean" and result["ticks"]>60:
                result["energy"]+=r.power.draw/3600
                result["native"]+=r.engine.rate
                if out is not None:
                    result["output"]+=out
                    result["valid"]+=1
                    result["bad"]+=int(out<hz*88/90)
        return snap
    step(100)
    expected=user
    if fault=="stale":
        r.engine.stale_until=r.clock()+rng.randint(5,12)
        step(13)
        # after recovery the coordinator may immediately reacquire
    elif fault=="corrupt":
        field,value=rng.choice((("app_id","bad"),("refresh_ns",1e-300),("policy","bad"),("time_ns",float("inf")),("req_base_fps",None)))
        step(1,lambda st,j:{**st,field:value})
        require(not r.power.owned and abs(r.power.tdp-user)<.01,"corrupt status restoration")
    elif fault=="restart":
        r.engine.restart()
        step(2)
    elif fault=="suspend":
        r.clock.t+=rng.uniform(30,1800)
        step(1)
    elif fault=="charger":
        r.sensors.external_power=not r.sensors.external_power
        r.power.steamos_power_source()
        step(8)
    elif fault=="switch":
        for m in rng.sample(list(MODES),4)+["off",mode]:
            r.settings.set_mode(m)
            step(20)
            if m=="off":
                require(not r.power.owned and abs(r.power.tdp-user)<.01,"disable restoration")
    elif fault=="manual":
        # Set a distinct value below the original ceiling, outside the
        # charger grace interval, then ensure the plugin respects it.
        manual=max(r.power.minimum,user-1.5)
        if abs(manual-r.power.tdp)<.1:manual=max(r.power.minimum,user-2.5)
        r.power.steam_slider(manual)
        expected=manual
        step(35)
        require(abs(r.power.tdp-manual)<.01 and not r.power.owned,"manual override")
    elif fault=="counter":
        # Rollback/reset, unknown frame counts and duplicate timestamps.
        original=r.engine.status()
        step(3,lambda st,j:{**st,"time_ns":original["time_ns"],"sources":0} if j<2 else {**st,"sources":None})
    snap=step(150)
    result["writes"]=r.power.writes
    # The last measured tick can legitimately send a new policy. Do
    # not confuse normal in-flight acknowledgement with a failure.
    # Require the exact outstanding revision to be confirmed within
    # the protocol deadline. Keep A/B measurements at the same fixed
    # horizon; only safety checks continue during the bounded drain.
    policy=snap.get("policy",{})
    if policy.get("state")=="applying":
        pending=r.service.coord.pending
        require(pending is not None and pending.rev==policy.get("rev"),"inconsistent pending policy")
        revision=pending.rev
        from gfg_plugin.policy import CONFIRM_TIMEOUT_S
        deadline=pending.sent_at+CONFIRM_TIMEOUT_S
        confirmed=False
        while r.clock()<=deadline:
            snap=step(1,measure=False)
            result["terminal_ack_ticks"]+=1
            if r.service.coord.s.confirmed_rev==revision:
                confirmed=True
                break
        require(confirmed,"pending revision did not confirm before deadline")
    else:
        require(policy.get("state")=="confirmed","policy did not recover")
    if mode=="battery" and hz==90 and fault!="manual":
        require(snap.get("pilot",{}).get("point")==30,"battery base changed")
    r.service.stop()
    require(not r.power.owned and abs(r.power.tdp-expected)<.01,"final restore")
    require(r.engine._int("kfg_multiplier")==0,"FG remains enabled")
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--suite",choices=("fault","clean"),required=True)
    p.add_argument("--shard",type=int,required=True)
    p.add_argument("--shards",type=int,default=8)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    total=4096 if a.suite=="fault" else 1024
    rows=[]
    failures=[]
    for i in range(a.shard,total,a.shards):
        try:rows.append(run_case(i,a.suite))
        except Exception as e:
            failures.append({"id":i,"error":f"{type(e).__name__}: {e}"})
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps({"suite":a.suite,"shard":a.shard,"expected":len(range(a.shard,total,a.shards)),"rows":rows,"failures":failures},indent=1))
    print(f"{a.suite} shard {a.shard}: {len(rows)} passed, {len(failures)} failed; {sum(r['ticks'] for r in rows)} simulated ticks")
    for e in failures[:10]:print(e)
    # Keep evidence even on failure. The summary job gates packaging.
if __name__=="__main__":main()
