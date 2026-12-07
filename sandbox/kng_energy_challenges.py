"""Phase 14 disjoint energy/stability holdout.
Exogenous conditions are fixed per seed. The controller does not see labels.
These are variants of the synthetic plant, not hardware-calibrated traces.
"""
import random
from sandbox.kng_plant import Game,Load

def energy_stress(seed):
    r=random.Random(seed)
    family=("idle_tail","race_to_idle","bursty_compile","fg_only","coupled_wait")[seed%5]
    game=Game(r.choice((20,30,40,45)),r.choice((2.,3.)),r.uniform(12,21),r.uniform(10,20),
              r.uniform(.4,.85),r.uniform(2.,4.3),r.uniform(.1,.90),r.uniform(20,35),
              r.uniform(.35,.70) if family=="race_to_idle" else r.uniform(0,.35))
    events=[];t=25
    while t<410:
        if family=="idle_tail":
            dur=r.randint(8,28);quiet=r.randint(25,65);cause=r.choice(("gpu","cpu"))
        elif family=="race_to_idle":
            dur=r.randint(5,20);quiet=r.randint(6,30);cause=r.choice(("gpu","cpu","mixed"))
        elif family=="bursty_compile":
            dur=r.randint(2,7);quiet=r.randint(3,14);cause="compile"
        elif family=="fg_only":
            dur=r.randint(3,20);quiet=r.randint(5,28);cause="fg"
        else:
            dur=r.randint(12,35);quiet=r.randint(5,24);cause="io"
        events.extend([(t,min(420,t+dur),cause),(t+dur,min(420,t+dur+quiet),"light")])
        if family=="coupled_wait":
            events.append((t+2,min(420,t+dur-1),"cpu"))
        if family in ("coupled_wait","bursty_compile") and r.random()<.30:
            events.append((t+dur-2,min(420,t+dur+3),"sensor"))
        t+=dur+quiet
    loads=[]
    for t in range(420):
        c=.82;d=.92;wait=fg=bias=1.;temp=15.;sd=fd=dd=False
        for a,b,k in events:
            if a<=t<b:
                if k=="gpu":d*=1.8
                elif k=="cpu":c*=1.8
                elif k=="mixed":d*=1.45;c*=1.45
                elif k=="compile":c*=1.8;wait*=.80
                elif k=="fg":fg*=.55
                elif k=="io":wait*=.52
                elif k=="light":c*=.68;d*=.68
                elif k=="sensor":sd=t%2==0;dd=t%3==0;fd=t%4==0
        loads.append(Load(c,d,wait,fg,r.uniform(.97,1.03),sd,fd,dd,bias,temp))
    return game,loads,family,events,{}
