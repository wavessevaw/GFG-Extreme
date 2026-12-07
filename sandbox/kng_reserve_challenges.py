"""Phase 9 holdout: reserve estimation under duty cycles and stale/load transitions."""
import random
from sandbox.kng_plant import Game,Load

def reserve_stress(seed):
    r=random.Random(seed)
    family=("brief_recovery","duty_cycle","persistent_wait","headroom_mirage","long_mixed_recovery")[seed%5]
    game=Game(r.choice((20,30,40,45)),r.choice((2.,3.)),r.uniform(13,21),r.uniform(12,19),
              r.uniform(.42,.85),r.uniform(2.4,4.),r.uniform(.25,.87),r.uniform(22,33),r.uniform(.05,.4))
    events=[]
    t=45
    while t<310:
        if family=="brief_recovery":
            dur=r.randint(6,16);quiet=r.randint(2,7);cause=r.choice(("gpu","cpu"))
        elif family=="duty_cycle":
            dur=r.randint(3,8);quiet=r.choice((5,8,15,24));cause="gpu"
        elif family=="persistent_wait":
            dur=r.randint(15,35);quiet=r.randint(6,22);cause="io"
        elif family=="headroom_mirage":
            dur=r.randint(8,24);quiet=r.randint(4,12);cause="competition"
        else:
            dur=r.randint(9,24);quiet=r.randint(16,45);cause=r.choice(("gpu","cpu","compile","competition"))
        events.append((t,min(320,t+dur),cause))
        events.append((t+dur,min(320,t+dur+quiet),"light"))
        if family in ("headroom_mirage","long_mixed_recovery"):
            events.append((max(t,t+dur-3),min(320,t+dur+4),"sensor"))
        if family=="persistent_wait" and r.random()<.5:
            events.append((t+2,min(320,t+dur),"cpu"))
        t+=dur+quiet
    loads=[]
    for t in range(320):
        c=.78;d=.86;wait=fg=bias=1.;temp=15.;sd=fd=dd=False
        for a,b,k in events:
            if a<=t<b:
                if k=="gpu":d*=1.8
                elif k=="cpu":c*=1.8
                elif k=="compile":c*=1.8;wait*=.85
                elif k=="io":wait*=.48
                elif k=="competition":bias=.48 if t%2 else 1.8;temp=9.5
                elif k=="light":c*=.62;d*=.62
                elif k=="sensor":sd=t%2==0;dd=t%3==0;fd=t%4==0
        loads.append(Load(c,d,wait,fg,r.uniform(.97,1.03),sd,fd,dd,bias,temp))
    return game,loads,family,events,{}
