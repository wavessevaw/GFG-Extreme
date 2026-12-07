"""Phase 10 synthetic holdout: high inertia, repeated bursts, overlapping faults.
No latent state or event labels are provided to controllers.
"""
import random
from sandbox.kng_plant import Game,Load

def trust_stress(seed):
    r=random.Random(seed)
    family=("slow_settle","alternating_bursts","moving_floor","compound_reversal","low_latency_recovery")[seed%5]
    inertia=r.uniform(.70,.94) if family=="slow_settle" else r.uniform(.08,.75)
    game=Game(r.choice((20,30,40,45)),r.choice((2.,3.)),r.uniform(13,21),r.uniform(12,19),
              r.uniform(.42,.85),r.uniform(2.4,4.),inertia,r.uniform(22,33),r.uniform(.05,.4))
    events=[];t=40
    while t<345:
        cause=r.choice(("gpu","cpu","compile","competition"))
        if family=="alternating_bursts":cause=r.choice(("gpu","cpu"))
        if family=="moving_floor":cause="drift"
        dur=r.randint(4,20);quiet=r.choice((2,4,6,9,16,30,45))
        events.append((t,min(360,t+dur),cause))
        events.append((t+dur,min(360,t+dur+quiet),"light"))
        if family=="compound_reversal":
            events.append((t+2,min(360,t+dur+2),"io"))
            events.append((max(t,t+dur-3),min(360,t+dur+4),"sensor"))
        t+=dur+quiet
    loads=[]
    for t in range(360):
        c=.78;d=.86;wait=fg=bias=1.;temp=15.;sd=fd=dd=False
        for a,b,k in events:
            if a<=t<b:
                if k=="gpu":d*=1.8
                elif k=="cpu":c*=1.8
                elif k=="compile":c*=1.8;wait*=.85
                elif k=="io":wait*=.48
                elif k=="competition":bias=.48 if t%2 else 1.8;temp=9.5
                elif k=="light":c*=.62;d*=.62
                elif k=="drift":
                    c*=1.+.8*(t-a)/max(1,b-a)
                    d*=1.+.7*(t-a)/max(1,b-a)
                elif k=="sensor":sd=t%2==0;dd=t%3==0;fd=t%4==0
        loads.append(Load(c,d,wait,fg,r.uniform(.97,1.03),sd,fd,dd,bias,temp))
    return game,loads,family,events,{}
