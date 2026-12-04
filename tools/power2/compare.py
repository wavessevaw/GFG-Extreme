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
        if scene=="missing":
            read=rig.engine.status
            rig.engine.status=lambda *a,**kw: ({**read(*a,**kw),"fresh":False} if 1600<=rig.clock()<1640 else read(*a,**kw))
        play(rig,1500,events)
        data=metrics(rig,skip=600)
        gov=[e for e in rig.log if e["src"]=="governor"]
        data["writes"]=sum(e["kind"]=="governor-tdp" for e in gov)
        data["failed_probes"]=sum(e["kind"]=="governor-floor" for e in gov)
        data["median_source_fps"]=statistics.median(r["rate"] for r in rig.timeline[600:])
        data["trial_accepts"]=sum(e.get("result")=="accepted" for e in gov)
        rows[mode+"-"+scene]=data
Path(sys.argv[2]).write_text(json.dumps(rows,indent=2)+"\n")
