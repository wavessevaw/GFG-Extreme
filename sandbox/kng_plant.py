"""Synthetic APU plant for KNG. No hardware calibration is implied.
Exogenous workload is generated independently of the power action; every branch
shares the same future workload and noise. Latent cause is never a model input.
"""
from dataclasses import dataclass, replace
import math
import random

@dataclass(frozen=True)
class State:
    limit: float
    effective: float
    temp: float
    age: int
    launch: int
    cpu: float=0.
    gpu: float=0.
    sensor_age: int=0

@dataclass(frozen=True)
class Load:
    cpu: float
    gpu: float
    wait: float
    fg: float
    noise: float
    sensor_drop: bool
    frame_drop: bool
    draw_drop: bool
    allocation_bias: float = 1.
    thermal_limit: float = 15.

@dataclass(frozen=True)
class Game:
    cap: int
    mult: float
    cpu_eff: float
    gpu_eff: float
    exponent: float
    overhead: float
    inertia: float
    ambient: float
    race_to_idle: float = .0

def scenario(seed,steps=100,split="train",family=None):
    rng=random.Random(seed)
    cap=rng.choice((20,30,40,45))
    # Held-out distribution: wider response curves, stronger overhead and lag.
    test=split!="train"
    g=Game(cap,rng.choice((2.,3.)),rng.uniform(10,22),rng.uniform(8,19),
           rng.uniform(.38,.85 if test else .70),rng.uniform(2,4 if test else 3.4),
           rng.uniform(.15,.80 if test else .55),rng.uniform(20,32))
    cpu=rng.uniform(.65,1.45)
    gpu=rng.uniform(.65,1.45)
    types=("steady","gpu","cpu","io","compile","fg","mixed")
    cause=family or rng.choice(types)
    loads=[]
    onset=rng.randint(8,steps-22)
    duration=rng.randint(2,20)
    for t in range(steps):
        active=onset<=t<onset+duration
        c=cpu*(1+.06*math.sin(t/11)); d=gpu*(1+.10*math.sin(t/15))
        wait=1.; fg=1.
        if active:
            if cause=="gpu":d*=1.8
            elif cause=="cpu":c*=1.85
            elif cause=="io":wait=rng.uniform(.35,.68)
            elif cause=="compile":c*=2.0;wait=.75
            elif cause=="fg":fg=.55;d*=1.15
            elif cause=="mixed":d*=1.45; c*=1.45;wait=.82
        loads.append(Load(c,d,wait,fg,rng.uniform(.97,1.03),
                          rng.random()<.04,rng.random()<.025,rng.random()<.035))
    return g,loads,cause,onset,duration

def step(g,s,l,target):
    target=max(4.,min(15.,float(target)))
    effective=s.effective*g.inertia+target*(1-g.inertia)
    budget=max(.25,min(effective,l.thermal_limit)-g.overhead)
    # Share dynamic power between CPU and GPU according to relative requested work.
    cw=max(.15,min(.85,l.cpu*l.allocation_bias/(l.cpu*l.allocation_bias+l.gpu)))
    cpu_power=max(.1,budget*cw)
    gpu_power=max(.1,budget*(1-cw))
    cpu_cap=g.cpu_eff*cpu_power**g.exponent/l.cpu
    gpu_cap=g.gpu_eff*gpu_power**g.exponent/(l.gpu*(1+.12*(g.mult-1)))
    # An I/O wait limits the source rate independently of TDP.
    native=min(g.cap,cpu_cap*l.noise,gpu_cap*l.noise,g.cap*l.wait)
    ratio=native/g.cap
    pace=min(1.,ratio*l.fg)
    c_busy=min(1.,native/max(cpu_cap,1e-6))*l.wait
    g_busy=min(1.,native/max(gpu_cap,1e-6))*l.wait
    # Draw can be low under CPU bottleneck or a blocked source; not a proxy for FPS.
    need=g.overhead+cpu_power*c_busy+gpu_power*g_busy
    draw=min(effective,need+g.race_to_idle*max(0.,effective-need))
    temp=s.temp+(g.ambient+17+2.7*draw-s.temp)*.025
    age=s.age+1 if target==s.limit else 0
    sensor_age=(s.sensor_age+1)%2
    cpu,gpu=(c_busy*100,g_busy*100) if sensor_age==0 else (s.cpu,s.gpu)
    ns=State(target,effective,temp,age,s.launch+1,cpu,gpu,sensor_age)
    obs=dict(real=None if l.frame_drop else native,pace=None if l.frame_drop else pace,
        tdp=target,draw=None if l.draw_drop else draw,
        cpu=None if l.sensor_drop else cpu,gpu=None if l.sensor_drop else gpu,
        temp=temp,cap=g.cap,fault=1-l.fg,age=age,launch=ns.launch,mult=g.mult,gap=1.)
    return ns,obs,(ratio,pace,draw/15)

def stress_scenario(seed,steps=240,split="test"):
    """Multiple interacting, exogenous workload changes, some not seen in training.
    Event schedule is not exposed to the policy. Randomness is fixed per seed.
    """
    rng=random.Random(seed ^ 0x918FA)
    g,_,_,_,_=scenario(seed,steps,"train" if split=="train" else "test")
    g=replace(g,race_to_idle=rng.uniform(0,.35),ambient=rng.uniform(18,34),
              inertia=rng.uniform(.15,.65 if split=="train" else .85))
    family=rng.choice(("bursts","load_return","mixed_sequence","telemetry","competition","thermal"))
    events=[]
    t=rng.randint(3,14)
    types=("io","gpu","cpu","compile","fg","light","mixed","sensor")
    if family=="load_return":
        types=("gpu","light","cpu","light")
    if family=="bursts":
        types=("io","compile","io","fg","gpu")
    if family=="telemetry":
        types=("sensor","io","cpu","light","sensor")
    if family=="competition":
        types=("cpu","gpu","competition","mixed","light")
    if family=="thermal":
        types=("gpu","thermal","light","thermal","cpu")
    while t<steps-3:
        kind=rng.choice(types)
        d=rng.randint(1,7) if family=="bursts" else rng.randint(2,25)
        if kind=="light":
            d=rng.randint(9,35)
        events.append((t,min(steps,t+d),kind))
        t+=d+rng.randint(-2,9)
        t=max(t,events[-1][0]+1)
    c0=rng.uniform(.50,1.20);d0=rng.uniform(.50,1.20)
    loads=[]
    for t in range(steps):
        c=c0*(1+.10*math.sin(t/13));d=d0*(1+.15*math.sin(t/19))
        wait=fg=bias=1.;limit=15.
        sd=rng.random()<.035;fd=rng.random()<.02;dd=rng.random()<.03
        for start,end,kind in events:
            if not start<=t<end:continue
            if kind=="io":wait*=rng.uniform(.32,.68)
            elif kind=="compile":c*=1.8;wait*=.85
            elif kind=="cpu":c*=1.8
            elif kind=="gpu":d*=1.85
            elif kind=="fg":fg*=.6;d*=1.12
            elif kind=="light":c*=.68;d*=.60
            elif kind=="mixed":c*=1.45;d*=1.5;wait*=.8
            elif kind=="competition":bias*=rng.choice((.55,1.7))
            elif kind=="sensor":sd=True;dd=True;fd=fd or (t%4==0)
            elif kind=="thermal":limit=min(limit,9.5)
        loads.append(Load(c,d,max(.2,wait),max(.3,fg),rng.uniform(.96,1.04),sd,fd,dd,bias,limit))
    return g,loads,family,events
