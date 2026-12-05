"""Lite's only in-game overlay: FPS and TDP. Reuse the service's measured values."""
import math
import os
import struct
import tempfile
import time
from functools import lru_cache
from pathlib import Path

PATH = Path("/dev/shm/gfg-lite-hud.raw")
HEADER = struct.Struct("<8I")
W, H = 136, 76
GREEN = (82, 214, 74)
WHITE = (242, 246, 243)
LABEL = (207, 214, 209)
PANEL = (11, 16, 12)
TRACK = (48, 57, 49)
# 5 by 7 glyphs; only the digits and two fixed labels are supported.
GLYPHS = {
 "0":(14,17,19,21,25,17,14),"1":(4,12,4,4,4,4,14),"2":(14,17,1,2,4,8,31),
 "3":(30,1,1,14,1,1,30),"4":(2,6,10,18,31,2,2),"5":(31,16,16,30,1,1,30),
 "6":(14,16,16,30,17,17,14),"7":(31,1,2,4,8,8,8),"8":(14,17,17,14,17,17,14),
 "9":(14,17,17,15,1,1,14),".":(0,0,0,0,0,12,12),"-":(0,0,0,31,0,0,0),
 "F":(31,16,16,30,16,16,16),"P":(30,17,17,30,16,16,16),"S":(15,16,16,14,1,1,30),
 "T":(31,4,4,4,4,4,4),"D":(30,17,17,17,17,17,30),"W":(17,17,17,21,21,21,10),
 " ":(0,0,0,0,0,0,0),
}

def number(v):
    return float(v) if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>=0 else None

def metric(v, ceiling, decimals=0):
    v=number(v)
    ceiling=number(ceiling) or 1
    return ("-" if v is None else format(v,f".{decimals}f"), 0 if v is None else round(64*min(1,v/ceiling)))

def pixel(buf,x,y,rgb):
    if 0<=x<W and 0<=y<H:
        r,g,b=rgb
        i=(y*W+x)*4
        buf[i:i+4]=bytes((b,g,r,255))

def text(buf,cx,y,value,scale,rgb):
    width=(len(value)*6-1)*scale
    x=cx-width//2
    for ch in value:
        for j,row in enumerate(GLYPHS[ch]):
            for k in range(5):
                if row & (16>>k):
                    for dy in range(scale):
                        for dx in range(scale):
                            pixel(buf,x+k*scale+dx,y+j*scale+dy,rgb)
        x+=6*scale

@lru_cache(maxsize=1)
def geometry():
    base=bytearray(W*H*4)
    for y in range(H):
        for x in range(W):
            dx=max(0,8-x,x-(W-9))
            dy=max(0,8-y,y-(H-9))
            if dx*dx+dy*dy<=64:
                pixel(base,x,y,PANEL)
    rings=[]
    for cx in (36,100):
        pts=[]
        for y in range(2,59):
            for x in range(cx-28,cx+29):
                dx,dy=x-cx,y-30
                radius=math.hypot(dx,dy)
                alpha=max(0,min(1,2.1-abs(radius-24)))
                if alpha:
                    angle=(math.atan2(dx,-dy)%(2*math.pi))/(2*math.pi)
                    pts.append((x,y,angle,alpha))
        rings.append(pts)
    return bytes(base),rings

@lru_cache(maxsize=64)
def render(fps,tdp):
    base,rings=geometry()
    buf=bytearray(base)
    for cx,pts,(value,fill),label in zip((36,100),rings,(fps,tdp),("FPS","TDP W")):
        for x,y,angle,alpha in pts:
            color=GREEN if fill and angle<=fill/64 else TRACK
            rgb=tuple(round(a+(b-a)*alpha) for a,b in zip(PANEL,color))
            pixel(buf,x,y,rgb)
        text(buf,cx,23,value,2 if len(value)<=4 else 1,WHITE)
        text(buf,cx,62,label,1,LABEL)
    return bytes(buf)

class Hud:
    def __init__(self,path=PATH,clock=time.monotonic):
        self.path=Path(path)
        self.clock=clock
        self.key=None
        self.last=-1e9
        self.shown=False
        self.seq=0

    def hide(self):
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            pass
        self.shown=False
        self.key=None

    def tick(self,enabled,snapshot):
        e=snapshot.get("engine") or {}
        if not enabled or not snapshot.get("game") or not e.get("fresh") or not e.get("lite_capable") or e.get("steam_ui"):
            if self.shown:
                self.hide()
            return
        now=self.clock()
        if now-self.last<0.98:
            return
        self.last=now
        g=snapshot.get("governor") or {}
        live=snapshot.get("live") or {}
        tdp=g.get("tdp_w")
        if tdp is None: tdp=g.get("observed_tdp_w")
        key=(metric(live.get("fps"),snapshot.get("refresh") or 90),metric(tdp,g.get("ceiling_w") or 15,1))
        tmp=None
        try:
            if key==self.key and self.shown:
                try:
                    os.utime(self.path,None,follow_symlinks=False)
                    return
                except OSError:
                    pass
            self.seq=(self.seq+1)&0xffffffff
            with tempfile.NamedTemporaryFile(dir=self.path.parent,prefix=".gfg-lite-hud-",delete=False) as f:
                tmp=Path(f.name)
                f.write(HEADER.pack(0x4847464b,1,W,H,1,12,self.seq,0))
                f.write(render(*key))
                os.fchmod(f.fileno(),0o644)
            os.replace(tmp,self.path)
            self.key=key
            self.shown=True
        except OSError:
            if tmp is not None:
                try: tmp.unlink(missing_ok=True)
                except OSError: pass
