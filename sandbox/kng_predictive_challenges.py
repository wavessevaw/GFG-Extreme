"""Novel temporal workload families. Event timing is not exposed to policy.
Some cycles repeat, others drift, stop abruptly or are random controls.
"""
import random
from sandbox.kng_plant import Game,Load

def predictive_stress(seed):
    r=random.Random(seed)
    family=("regular_cycle","jittered_cycle","cycle_break","aperiodic_control","period_shift")[seed%5]
    game=Game(r.choice((30,40,45)),r.choice((2.,3.)),r.uniform(13,20),r.uniform(12,18),
              r.uniform(.42,.80),r.uniform(2.4,3.8),r.uniform(.25,.82),r.uniform(22,33),r.uniform(.05,.3))
    events=[];t=40;period=r.randint(18,30);n=0
    while t<405:
        dur=r.randint(4,8)
        cause="gpu" if seed%2 else "cpu"
        events.append((t,min(420,t+dur),cause))
        if family=="aperiodic_control":gap=r.randint(10,48)
        elif family=="jittered_cycle":gap=period+r.randint(-3,3)
        elif family=="period_shift":gap=period if n<5 else period+9
        else:gap=period
        events.append((t+dur,min(420,t+gap),"light"))
        t+=gap;n+=1
        if family=="cycle_break" and n==5:break
    loads=[]
    for t in range(420):
        c=.82;d=.92;wait=fg=bias=1.;temp=15.;sd=fd=dd=False
        for a,b,k in events:
            if a<=t<b:
                if k=="gpu":d*=1.85
                elif k=="cpu":c*=1.85
                elif k=="light":c*=.75;d*=.75
        if family=="aperiodic_control" and r.random()<.035:wait=.5
        if family=="jittered_cycle" and r.random()<.025:dd=True
        loads.append(Load(c,d,wait,fg,r.uniform(.98,1.02),sd,fd,dd,bias,temp))
    return game,loads,family,events,{}
