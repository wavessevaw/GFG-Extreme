"""New held-out volatility sequences, not used to fit the neural weights.
Some light intervals are false reprieves; others are long enough to release.
"""
import random
from sandbox.kng_plant import Game,Load

def volatile(seed):
    r=random.Random(seed)
    family=("false_reprieve","bursty_io_compute","slow_demand_drift","recovery_alias","mixed_tail")[seed%5]
    game=Game(r.choice((20,30,40)),r.choice((2.,3.)),r.uniform(13,21),r.uniform(12,19),
              r.uniform(.42,.78),r.uniform(2.4,3.8),r.uniform(.25,.83),r.uniform(22,32),r.uniform(.05,.35))
    events=[];t=55
    while t<295:
        heavy=r.choice(("gpu","cpu","compile","competition"))
        if family=="false_reprieve":heavy="gpu"
        if family=="bursty_io_compute":heavy=r.choice(("compile","cpu","io"))
        if family=="slow_demand_drift":heavy="drift"
        dur=r.randint(5,20)
        events.append((t,min(300,t+dur),heavy))
        if family=="recovery_alias" or (family=="mixed_tail" and r.random()<.5):
            events.append((t+dur-2,min(300,t+dur+5),"sensor"))
        if family=="bursty_io_compute":events.append((t+2,min(300,t+dur+2),"io"))
        pause=r.choice((2,3,4,5,8,18,30,55))
        events.append((t+dur,min(300,t+dur+pause),"light"))
        t+=dur+pause
    loads=[]
    for t in range(300):
        c=.76;d=.86;wait=fg=bias=1.;temp=15.;sd=fd=dd=False
        for a,b,k in events:
            if a<=t<b:
                if k=="gpu":d*=1.8
                elif k=="cpu":c*=1.8
                elif k=="compile":c*=1.7;wait*=.85
                elif k=="io":wait*=.46
                elif k=="competition":bias=.48 if t%2 else 1.8;temp=9.8
                elif k=="drift":
                    c*=1.+.8*(t-a)/max(1,b-a)
                    d*=1.+.6*(t-a)/max(1,b-a)
                elif k=="light":c*=.62;d*=.62
                elif k=="sensor":sd=t%2==0;dd=t%3==0;fd=t%4==0
        loads.append(Load(c,d,wait,fg,r.uniform(.97,1.03),sd,fd,dd,bias,temp))
    return game,loads,family,events,{}
