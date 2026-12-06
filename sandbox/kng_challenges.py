"""Holdout challenges not used in training. Exact exogenous schedules."""
from dataclasses import replace
import random
from sandbox.kng_plant import Game,Load,stress_scenario

def surprise(seed):
    rng=random.Random(seed)
    family=("lease_return","rapid_reversal","policy_shift","sensor_alias","thermal_competition")[seed%5]
    game,loads,_,events=stress_scenario(seed,260,"test")
    contexts={}
    if family=="lease_return":
        game=Game(30,3.,rng.uniform(15,18),rng.uniform(14,17),.60,2.7,.35,25.,.18)
        events=[(85,115,"gpu"),(115,170,"light"),(170,190,"cpu"),(190,260,"light")]
        loads=[]
        for t in range(260):
            c=.74;d=.80
            if 85<=t<115:d=1.48
            if 115<=t<170 or t>=190:c=.57;d=.55
            if 170<=t<190:c=1.48
            loads.append(Load(c,d,1.,1.,rng.uniform(.99,1.01),False,False,False))
    elif family=="rapid_reversal":
        events=[]
        for t in range(70,240,7):
            kind=rng.choice(("io","gpu","cpu","fg"))
            events.append((t,t+3,kind))
            for j in range(t,min(t+3,len(loads))):
                l=loads[j]
                loads[j]=replace(l,cpu=l.cpu*(1.9 if kind=="cpu" else 1.),
                    gpu=l.gpu*(1.9 if kind=="gpu" else 1.),
                    wait=.40 if kind=="io" else l.wait,fg=.5 if kind=="fg" else l.fg)
    elif family=="policy_shift":
        # cap, multiplier, requested mode override, AC, pilot hold
        contexts={50:(20,3.,None,False,2),105:(45,2.,None,False,3),
                  150:(30,3.,"quality",True,2),185:(30,3.,None,True,2),
                  225:(20,3.,None,False,2)}
    elif family=="sensor_alias":
        for start in (45,95,160,210):
            events.append((start,start+10,"sensor_alias"))
            for j in range(start,start+10):
                loads[j]=replace(loads[j],wait=.45 if j<start+4 else loads[j].wait,
                                 draw_drop=j%3==0,frame_drop=j%4==0)
    elif family=="thermal_competition":
        for start in (60,120,180):
            events.append((start,start+15,"thermal_competition"))
            for j in range(start,start+15):
                loads[j]=replace(loads[j],allocation_bias=.40 if j%2 else 2.2,thermal_limit=8.5)
    return game,loads,family,events,contexts
