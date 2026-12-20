"""Experimental KNG adapter; the legacy Governor owns the actuator.
Only one policy can write a limit at a time. No production ML dependency.
The single network is from Phase 11, calibrated in Phase 13; control flags
23 are the Phase 15 single-network energy candidate, not a stable release.
"""
import json
import os
from pathlib import Path
from .kng_risk import RiskModel, TARGETS
from .neural_governor import FEATURES, action_features, finite
from .kng_controller_adaptive_energy import adaptive_arm
from .kng_battery_cycle import BatteryCycle, AutopilotCycle
from .kng_output_cycle import OutputCycle
from .kng_predictive_battery import PredictiveBattery

MODEL_PATH=Path(__file__).with_name("data")/"kng-single.json"
OPT_OUT="legacy-governor"
Controller=adaptive_arm(23)

class SingleRisk:
    def __init__(self,model,cal):
        self.models=[model]
        self.cal=cal
    @classmethod
    def load(cls,path=MODEL_PATH):
        d=json.loads(Path(path).read_text())
        if (d["schema"]!=3 or tuple(d["features"])!=FEATURES or
                tuple(d["targets"])!=TARGETS or len(d["models"])!=1):
            raise ValueError("incompatible KNG model")
        cal=d["calibration"]
        threshold=cal["threshold"]
        if not finite(threshold) or not 0<=threshold<=.25:
            raise ValueError("invalid calibration")
        return cls(RiskModel(d["models"][0]),cal)
    def predict(self,h,w,target,cap,age):
        m=self.models[0]
        action = action_features(w,target,cap,age)
        if abs(action[1]) < 1e-8:
            # The hold target is defined to have zero incremental effect.
            y = [0.] * len(TARGETS)
        else:
            y = m.decode(m.encode(h),action)
        return dict(mean=y,max=y,min=y)

def configured(settings):
    # The experimental package defaults to KNG. Legacy service tests and
    # users may opt out explicitly; no settings migration or new UI toggle.
    if os.environ.get("GFG_EXPERIMENTAL_KNG","1").strip()!="1":
        return None
    if os.environ.get("GFG_EXPERIMENTAL_HPCG","0").strip()=="1":
        return None
    try:
        path=getattr(settings,"path",None)
        if path is not None and (Path(path).parent/OPT_OUT).exists():
            return None
        return KNGBridge(SingleRisk.load())
    except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError):
        # The 90 Hz measured controller does not use a neural model.
        # A missing/corrupt optional network must not silently disable it.
        return KNGBridge(None)

class KNGBridge:
    def __init__(self,model):
        self.model=model
        self.faulted_key=None
        self.reset()

    def reset(self):
        self.controller=Controller(self.model)
        self.active=False
        self.signature=None
        self.last_at=None
        self.seq=0
        self.invalid=0
        self.invalid_window=[]
        self.last_reason="idle"

    def transaction(self):
        return self.controller.tx if self.active else None

    def rollback_target(self):
        tx=self.transaction()
        return tx[2] if tx and tx[0] in ("probe","relative","undo","deficit") else None

    def fail(self,g,reason):
        self.faulted_key=g.key
        self.reset()
        g._kng_candidate=False
        # The verified actuator restore journal is the authoritative
        # recovery path if a write partially succeeds or raises.
        g.stop("kng-"+reason)
        return True

    def eligible(self,g,s,temp,objective):
        cap=s.get("cap")
        mult=s.get("kng_mult")
        return (g.owned and not g.paused and not g.restore_pending and
                self.faulted_key!=g.key and not g.experimental_hpcg and
                objective in ("battery","autopilot") and not g.dock and
                (self.model is not None or s.get("kng_output_control")) and
                not s.get("hold_ceiling") and bool(s.get("kng_eligible")) and
                finite(cap) and 20<=cap<=45 and finite(mult) and 2<=mult<=3.75+1e-6 and
                finite(temp) and temp<(85 if s.get("kng_output_control") else 80) and (s.get("kng_output_control") or not g.warm) and
                finite(g.tdp) and 4<=g.tdp<=15 and
                g.ceiling is not None and g.ceiling<=15)

    def external(self,g):
        target=self.rollback_target()
        self.reset()
        g._kng_candidate=False
        # Restore only the internal intended point. The legacy external
        # ownership handler decides whether SteamOS may be reclaimed.
        if target is not None:g.tdp=target

    def prepare(self,g,s,now,temp,objective):
        wanted=self.eligible(g,s,temp,objective)
        sig=(g.key,s.get("epoch"),s.get("cap"),objective,s.get("kng_mult"),
             s.get("ac"),g.dock,bool(s.get("kng_predictive_battery")),bool(s.get("kng_output_control")))
        if self.active and (not wanted or sig!=self.signature):
            old=self.rollback_target()
            verified=g._verified()
            if verified.get("external_change") or verified.get("owned") is False:
                self.external(g)
                return False
            self.reset()
            g._kng_candidate=False
            g._unlock("kng-context")
            g.window=[];g.window_start=now;g.recent.clear()
            g.last={"ok":None,"reason":"kng-context"}
            if old is not None and finite(temp) and temp<80 and not g.warm and g.owned:
                target=min(old,g._top())
                if target>g.tdp+.05:
                    try:
                        if not g._write(target,"kng-context-rollback",force=True):
                            return self.fail(g,"context-rollback-failed")
                    except Exception:
                        return self.fail(g,"context-rollback-error")
                    return True
        # Finish any inherited legacy transaction before entering KNG.
        g._kng_candidate=bool(wanted and not g.search_probe and
            g.probe_from is None and g.acquisition_restore is None)
        if g._kng_candidate:self.signature=sig
        return False

    def tick(self,g,s,now,temp):
        if not g._kng_candidate:return False
        if not self.active:
            cls=OutputCycle if s.get("kng_output_control") else BatteryCycle if g.objective=="battery" else AutopilotCycle
            if cls is OutputCycle and g.objective=="battery" and s.get("kng_predictive_battery"):
                cls=PredictiveBattery
            self.controller=cls(self.model,g.objective)
            self.active=True;self.last_at=None;self.seq=0;self.invalid=0;self.invalid_window=[]
            g._unlock("kng-enter")
            g.window=[];g.recent.clear();g.window_start=now
        dt=1. if self.last_at is None else now-self.last_at
        self.last_at=now
        protected=isinstance(self.controller,PredictiveBattery)
        interval_ok=.55<=dt<=(3.0 if isinstance(self.controller,OutputCycle) and not protected else 1.8)
        self.seq+=1 if interval_ok else 2
        w=g.tdp
        fresh=bool(s.get("kng_fresh"))
        real=s.get("real") if fresh else None
        pace=s.get("pace") if fresh else None
        draw=s.get("draw_w") if fresh else None
        # The legacy engine fault counters are authoritative. Do not
        # attribute a ring/budget fault to spare capacity or reduce TDP.
        fault=bool((s.get("ring_miss") or 0)>0 or (s.get("over_budget") or 0)>=1)
        if fault and not isinstance(self.controller,OutputCycle):pace=None
        if finite(pace):pace=max(0.,min(1.,pace))
        sensor_age=s.get("kng_sensor_age")
        sensor_ok=finite(sensor_age) and 0<=sensor_age<=3.0
        cpu=s.get("kng_cpu") if sensor_ok else None
        gpu=s.get("kng_gpu") if sensor_ok else None
        cpu=cpu if finite(cpu) and 0<=cpu<=100 else None
        gpu=gpu if finite(gpu) and 0<=gpu<=100 else None
        fg_fault=0.
        if finite(real) and finite(pace) and real>0:
            fg_fault=max(0.,min(1.,1-pace/max(.01,min(1.,real/g.cap))))
        launch=s.get("kng_launch_at")
        obs=dict(tdp=w,real=real,pace=pace,draw=draw,cap=g.cap,cpu=cpu,gpu=gpu,
                 temp=temp,age=max(0.,min(15.,now-g.changed_at)),
                 launch=max(0.,now-launch) if finite(launch) else 0.,
                 mult=s["kng_mult"],gap=max(0.,dt),fault=1. if fault else fg_fault)
        context=(self.signature,g.cap,s["kng_mult"],g.objective,g.ac)
        lo=float(g._limits()["low"]);hi=g._top()
        out=s.get("kng_output") if fresh else None
        refresh=s.get("kng_refresh")
        upper=s.get("kng_output_upper",out) if fresh else None
        output_mode=isinstance(self.controller,OutputCycle)
        valid=self.controller.output_valid(obs,out,refresh,upper) if output_mode else self.controller.valid(obs)
        self.invalid=0 if valid else self.invalid+1
        self.invalid_window=(self.invalid_window+[not valid or not interval_ok])[-16:]
        try:
            if output_mode:
                if protected:
                    obs.update(pressure=fault or bool(s.get("kng_pressure")),
                               warm=g.warm or temp>=80, hint=s.get("kng_start_w"))
                target,reason=self.controller.decide_output(self.seq,context,obs,out,refresh,lo,hi,upper=upper)
                # A session median is a one-shot acquisition probe, not
                # a permanent floor. Apply only with confirmed good frames
                # and no active trial, within the user's/thermal limits.
                hint=s.get("kng_start_w")
                if (not protected and finite(hint) and valid and self.transaction() is None
                        and self.seq>=self.controller.retry_at
                        and out>=88/90*refresh and real>=g.cap-.5
                        and not g.warm and temp<80 and interval_ok):
                    floor=max(lo,hi-3.) if g.objective=="autopilot" else lo
                    start=max(floor,min(hi,float(hint)))
                    if start<w-.05:
                        target,reason=start,"output-warm-start"
            else:
                target,reason=self.controller.decide(self.seq,context,obs,lo,hi,False)
            # Keep legacy hot/critical thermal guards; at warm temperatures
            # output-first may descend but cannot raise power.
            if output_mode and (g.warm or temp>=80) and finite(target) and target>w+.05:
                if self.controller.tx:
                    self.controller.tx=None
                    self.controller.rows.clear()
                target,reason=w,"warm-no-raise"
            self.last_reason=reason
            if not finite(target) or not lo-.01<=target<=hi+.01:
                return self.fail(g,"invalid-action")
            if abs(target-w)>.05:
                if not g._write(target,"kng-"+reason):
                    return self.fail(g,"actuator-failed")
                if abs(g.tdp-target)>.1:
                    return self.fail(g,"actuator-mismatch")
                if output_mode:self.controller.applied_output(self.seq,w,g.tdp,reason,obs,out,refresh,upper=upper)
                else:self.controller.applied(self.seq,w,g.tdp,reason,obs)
            if not output_mode and (self.invalid>=8 or (len(self.invalid_window)==16 and sum(self.invalid_window)>=8)) and self.transaction() is None:
                # A session lacking sufficiently fresh native/pace/draw
                # telemetry cannot validate KNG. Fall back to the old policy.
                return self.fail(g,"telemetry-unavailable")
        except Exception:
            return self.fail(g,"controller-error")
        # No experimental floor or stable point is written into the
        # legacy persistent GameModel/GameBook.
        settled=valid and self.controller.clean>=8 and self.transaction() is None
        g.last={"ok":True if settled else None,"reason":"kng-"+self.last_reason,
                "real":real,"pace":pace,"draw":draw,"output":out}
        g.held_at_tdp=settled
        return True
