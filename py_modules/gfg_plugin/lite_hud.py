"""Original 4.1.0 ring HUD, restricted to FPS and TDP. No second telemetry sampler."""
import os
import struct
import tempfile
import time
from pathlib import Path
from .kedavra.hud_render import render, scale_for, ring_frac, _num, GREEN, GREY, YELLOW, RED

PATH = Path("/dev/shm/gfg-lite-hud.raw")
HEADER = struct.Struct("<8I")

def items_for(snapshot):
    eng = snapshot.get("engine") or {}
    live = snapshot.get("live") or {}
    gov = snapshot.get("governor") or {}
    fps, real = _num(live.get("fps")), _num(live.get("real"))
    refresh = _num(snapshot.get("refresh")) or 90.0
    tdp = _num(gov.get("tdp_w"))
    if tdp is None:
        tdp = _num(gov.get("observed_tdp_w"))
    ceiling = _num(gov.get("ceiling_w")) or 15.0
    color = GREY if fps is None else GREEN if eng.get("state") != "active" or fps >= .97*refresh else YELLOW if fps >= .85*refresh else RED
    if snapshot.get("eclipse"):
        return [{"size":54,"w":4,"frac":ring_frac((fps or 0)/refresh),
                 "rgb":(182,144,255) if color==GREEN else color,
                 "text":str(round(fps)) if fps is not None else "-","style":"fps","sub":None,
                 "label":f"FPS · {round(real)} REAL" if real is not None else "FPS"}]
    return [
        {"size":54,"w":4,"frac":ring_frac((fps or 0)/refresh),"rgb":color,
         "text":str(round(fps)) if fps is not None else "-","style":"fps","sub":None,
         "label":f"FPS · {round(real)} REAL" if real is not None else "FPS"},
        {"size":48,"w":3.5,"frac":ring_frac((tdp or 0)/max(ceiling,tdp or 0)),"rgb":GREEN if tdp is not None else GREY,
         "text":(f"{tdp:.1f}" if tdp<10 else f"{tdp:.0f}") if tdp is not None else "—","style":"val","label":"TDP W"},
    ]

class Hud:
    def __init__(self,path=PATH,clock=time.monotonic):
        self.path=Path(path)
        self.clock=clock
        self.key=None
        self.last=-1e9
        self.shown=False
        self.seq=0
        self.fps_cache=None
        self.fps_at=-1e9
        self.fps_context=None

    def hide(self):
        try:
            self.path.unlink(missing_ok=True)
        except OSError:
            pass
        self.shown=False
        self.key=None
        self.fps_cache=None
        self.fps_at=-1e9
        self.fps_context=None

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
        scale=scale_for(int(_num(e.get("output_height")) or 800))
        # Display only: retain last measured FPS for at most three
        # seconds across short telemetry gaps, never across sessions.
        # A measured zero is valid and must not be hidden.
        ctx=(snapshot.get("app"),snapshot.get("refresh"),e.get("state"),e.get("predictive"))
        if ctx!=self.fps_context:
            self.fps_cache=None;self.fps_at=-1e9;self.fps_context=ctx
        live=snapshot.get("live") or {}
        fps=_num(live.get("fps"))
        if fps is not None:
            self.fps_cache=fps;self.fps_at=now
        elif not e.get("predictive") and self.fps_cache is not None and now-self.fps_at<=3.0:
            snapshot={**snapshot,"live":{**live,"fps":self.fps_cache}}
        items=items_for(snapshot)
        key=(scale,items)
        tmp=None
        try:
            if key==self.key and self.shown:
                try:
                    os.utime(self.path,None,follow_symlinks=False)
                    return
                except OSError:
                    pass
            w,h,pixels=render(items,scale)
            self.seq=(self.seq+1)&0xffffffff
            with tempfile.NamedTemporaryFile(dir=self.path.parent,prefix=".gfg-lite-hud-",delete=False) as f:
                tmp=Path(f.name)
                f.write(HEADER.pack(0x4847464b,1,w,h,1,round(12*scale),self.seq,0))
                f.write(pixels)
                os.fchmod(f.fileno(),0o644)
            os.replace(tmp,self.path)
            self.key=key
            self.shown=True
        except OSError:
            if tmp is not None:
                try: tmp.unlink(missing_ok=True)
                except OSError: pass
