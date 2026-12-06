"""Held-out paired stress: recurring rapid transitions and delayed load recovery."""
from dataclasses import replace
import random
from sandbox.kng_plant import Game,Load

def extra(seed):
    r=random.Random(seed)
    family=("recurrent_compile","short_light","long_light","overlap_fault","late_reversal")[seed%5]
    game=Game(30,3.,r.uniform(15,19),r.uniform(14,18),r.uniform(.48,.72),
              r.uniform(2.4,3.2),r.uniform(.2,.7),r.uniform(22,31),r.uniform(.10,.30))
    events=[]
    if family=="recurrent_compile":
        for t in range(65,250,17):
            events.extend([(t,t+6,"compile"),(t+4,t+8,"io"),(t+9,t+17,"light")])
    elif family=="short_light":
        for t in range(65,250,12):
            events.extend([(t,t+7,"gpu"),(t+7,t+12,"light")])
    elif family=="long_light":
        events=[(70,110,"gpu"),(110,185,"light"),(150,152,"io"),(185,205,"cpu"),(205,300,"light")]
    elif family=="overlap_fault":
        for t in range(70,250,23):
            events.extend([(t,t+10,"gpu"),(t+4,t+14,"sensor"),(t+9,t+18,"competition"),(t+15,t+23,"light")])
    else:
        events=[(65,95,"gpu"),(95,150,"light"),(150,154,"cpu"),(154,200,"light"),(200,225,"gpu"),(225,300,"light")]
    loads=[]
    for t in range(300):
        c=.72;d=.80;wait=fg=bias=1.;temp=15.;sd=fd=dd=False
        for a,b,k in events:
            if a<=t<b:
                if k=="gpu":d*=1.8
                elif k=="cpu":c*=1.9
                elif k=="compile":c*=1.9;wait*=.85
                elif k=="io":wait*=.45
                elif k=="light":c*=.62;d*=.62
                elif k=="sensor":sd=t%2==0;dd=t%3==0;fd=t%4==0
                elif k=="competition":bias=.48 if t%2 else 1.8;temp=10.
        loads.append(Load(c,d,wait,fg,r.uniform(.98,1.02),sd,fd,dd,bias,temp))
    return game,loads,family,events,{}
