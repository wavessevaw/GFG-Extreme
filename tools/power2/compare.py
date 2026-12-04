"""Run identical seeded game sessions against a selectable plugin checkout."""
import json
import statistics
import sys
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from sandbox.run import make_rig, play, metrics
from sandbox.vdeck import VGame

def capacity(scene,t):
    t -= 1000
    if scene == "gradual": return 1 + .2*min(1,max(0,(t-600)/400))
    if scene == "lighter": return 1.16 if t>=600 else 1
    if scene == "heavier": return .8 if t>=600 else 1
    if scene == "periodic": return 1.16 if int(t/120)%2 else 1
    return 1

rows={}
for mode in ("battery","autopilot"):
    for scene in ("constant","gradual","lighter","heavier","periodic","pipeline","restart","heat","missing"):
        game=VGame("power2",45,lambda t:capacity(scene,t))
        rig=make_rig(game,objective=mode,ambient=48 if scene=="heat" else 25)
        if scene=="restart":
            play(rig,600)
            model=rig.service.governor.model
            rig=make_rig(game,objective=mode)
            rig.service.governor.model=model
        events={}
        if scene=="pipeline":
            for t,k,on in [(600,"super_resolution",True),(720,"focus",False),(840,"blade",True),(960,"super_resolution",False),(1080,"blade",False)]:
                events[t]=lambda r,k=k,on=on:r.settings.set_core("default",k,on)
            for t, fg in [(1140, "off"), (1200, "auto")]:
                events[t] = lambda r, fg=fg: r.settings.update_profile("default", {"fg": fg})
        if scene=="missing":
            read=rig.engine.status
            rig.engine.status=lambda *a,**kw: ({**read(*a,**kw),"fresh":False} if 1600<=rig.clock()<1640 else read(*a,**kw))
        live_ticks = []
        tick = rig.service.tick
        def observed_tick():
            snap = tick()
            live_ticks.append(snap.get("live") or {})
            return snap
        rig.service.tick = observed_tick
        play(rig,1500,events)
        data=metrics(rig,skip=600)
        gov=[e for e in rig.log if e["src"]=="governor"]
        data["writes"]=sum(e["kind"]=="governor-tdp" for e in gov)
        data["failed_probes"]=sum(e["kind"]=="governor-floor" for e in gov)
        data["median_source_fps"]=statistics.median(r["rate"] for r in rig.timeline[600:])
        data["trial_accepts"]=sum(e.get("result")=="accepted" for e in gov)
        for key in ("pace", "fps"):
            values = [r[key] for r in live_ticks[600:] if r.get(key) is not None]
            data["mean_" + key] = round(statistics.fmean(values), 3) if values else None
        rows_steady = []
        block = []
        for row in rig.timeline[600:]:
            if block and (row["tdp"], row["cap"]) != (block[-1]["tdp"], block[-1]["cap"]):
                block.clear()
            if row["cap"] and row["rate"] >= .95 * row["cap"]:
                block.append(row)
                if len(block) == 24:
                    rows_steady.append((row["t"] - 600, row["tdp"]))
            else:
                block.clear()
        data["min_sustained_tdp"] = min((w for _, w in rows_steady), default=None)
        data["seconds_to_lower_held"] = next((t for t, w in rows_steady if w < rig.timeline[599]["tdp"]), None)
        rows[mode+"-"+scene]=data
Path(sys.argv[2]).write_text(json.dumps(rows,indent=2)+"\n")
