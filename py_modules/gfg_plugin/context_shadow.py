"""Read-only context observer. No actuator, governor or policy dependency.

All labels are hypotheses, never instructions. Time comes from the existing
monotonic Service clock. CPU/GPU samples are independent only when their
acquisition timestamp advances. APU readings without a source timestamp
are descriptive, never proof that two samples are independent.
"""
from collections import Counter, deque
import math


def number(v):
    if isinstance(v, bool) or not isinstance(v, (float, int)):
        return None
    return float(v) if math.isfinite(v) else None


class ContextShadow:
    def __init__(self):
        self.launch = None
        self.launch_at = None
        self.context = None
        self.last_frame = None
        self.last_at = None
        self.last_sensor = None
        self.evidence = deque(maxlen=4)
        self.clean_at = None
        self.phase = "unknown"
        self.label = "unknown"
        self.stats = Counter()
        self.pending = []
        self.last = {}

    def reset(self):
        self.launch = self.launch_at = None
        self._clear()
        self.pending.clear()

    def _clear(self):
        self.context = self.last_frame = self.last_at = self.last_sensor = None
        self.evidence.clear()
        self.clean_at = None
        self.phase = self.label = "unknown"

    def observe(self, now, app, sample, status, sensors, sensor_at, engine_at,
                *, confirmed, steam_ui, policy_matches, before_tdp):
        """One existing Service tick. Never assumes a stable menu is gameplay."""
        if not app or not sample.get("game"):
            self.reset()
            return {}
        if app != self.launch:
            self._clear()
            self.launch, self.launch_at = app, now
        cap = number(sample.get("cap"))
        key = (app, sample.get("key"), sample.get("epoch"), sample.get("objective"),
               sample.get("ac"), sample.get("dock"), cap, before_tdp)
        if key != self.context:
            self._clear()
            self.context = key
        gap = self.last_at is not None and not 0 < now - self.last_at <= 2.5
        self.last_at = now
        frame = number(engine_at)
        real, pace = number(sample.get("real")), number(sample.get("pace"))
        fresh = (confirmed and policy_matches and not steam_ui and cap is not None and cap > 0
                 and frame is not None and (self.last_frame is None or frame > self.last_frame)
                 and real is not None and real >= 0 and not gap
                 and (not sample.get("pace_required") or pace is not None))
        if frame is not None:
            self.last_frame = frame
        tdp, draw = number(before_tdp), number(sample.get("draw_w"))
        sensor_at = number(sensor_at)
        cpu, gpu = number(sensors.get("cpu_top_core_pct")), number(sensors.get("gpu_busy_pct"))
        sensor_valid = (sensor_at is not None and 0 <= now-sensor_at <= 3
                        and cpu is not None and 0 <= cpu <= 100
                        and gpu is not None and 0 <= gpu <= 100)
        distinct = sensor_valid and (self.last_sensor is None or sensor_at > self.last_sensor)
        if not fresh:
            self.evidence.clear()
            self.last_sensor = None
            self.clean_at = None
        elif distinct:
            self.last_sensor = sensor_at
            self.evidence.append((sensor_at, cpu, gpu, real/cap,
                                  None if tdp is None or draw is None else tdp-draw))
        elif not sensor_valid:
            self.evidence.clear()
            self.last_sensor = None
        launch_age = max(0, now-self.launch_at)
        native_bad = fresh and real < .93*cap
        fg_bad = fresh and ((pace is not None and pace < .93)
                            or (number(sample.get("over_budget")) or 0) >= 1
                            or (number(sample.get("ring_miss")) or 0) > 0)
        clean = fresh and real >= .97*cap and not fg_bad
        if clean:
            if self.clean_at is None:
                self.clean_at = now
        else:
            self.clean_at = None
        self.phase = ("ui" if steam_ui else "launch" if launch_age < 180 else
                      "running" if fresh else "unknown")
        q = list(self.evidence)[-2:]
        independent = (len(q)==2 and q[-1][0]-q[0][0]>=.8
                       and now-q[-1][0]<=3 and now-q[0][0]<=5)
        low = independent and all(c<65 and g<65 and r<.93 and h is not None and h>=2
                                  for _,c,g,r,h in q)
        busy = sensor_valid and (cpu>=85 or gpu>=85)
        if not fresh:
            label = "unknown"
        elif not native_bad and fg_bad:
            label = "fg_only"
        elif native_bad and busy:
            label = "resource_demand"
        elif native_bad and low:
            label = "stall_candidate"
        elif native_bad:
            label = "unexplained_deficit"
        elif clean:
            label = "cap_held"
        else:
            label = "mixed"
        self.label = label
        self.stats[label]+=1
        self.last = dict(phase=self.phase,label=label,launch_age_s=round(launch_age,1),
                         frame_fresh=bool(fresh),sensor_fresh=bool(sensor_valid),
                         independent_sensor_samples=len(self.evidence),
                         cpu_top=cpu,gpu_busy=gpu,real=real,pace=pace,cap=cap,
                         tdp=tdp,draw=draw,stable=bool(status.get("stable")),
                         probing=bool(status.get("probing")))
        return dict(self.last)

    def event(self, kind, fields):
        # Capture actual accepted writes, not attempted changes. Keep bounded.
        if kind in ("governor-tdp","governor-floor","governor-search-rejected",
                    "governor-search-accepted","governor-write-failed"):
            if len(self.pending)<16:
                self.pending.append((kind,dict(fields)))

    def drain(self):
        out=[]
        for kind,fields in self.pending:
            reason=str(fields.get("why",""))
            old,new=number(fields.get("was")),number(fields.get("watts"))
            raise_event=kind=="governor-tdp" and old is not None and new is not None and new>old+.05
            unsolicited=raise_event and reason.startswith(("fast-severe","fast-raise","window-failed")) and not self.last.get("probing")
            suggestion="legacy"
            if unsolicited and self.label=="stall_candidate":
                suggestion="review_transient_raise"
            elif kind=="governor-floor" and self.label=="stall_candidate":
                suggestion="review_durable_learning"
            out.append(dict(event=kind,reason=reason,was=old,watts=new,
                            suggestion=suggestion,**self.last))
            self.stats["event:"+suggestion]+=1
        self.pending.clear()
        return out
