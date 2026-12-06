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
        self.response = None
        self.context_since = None
        self.last_logged_label = None
        self.last_log_at = -1e9

    def reset(self):
        self.launch = self.launch_at = None
        self._clear()
        self.pending.clear()
        self.last = {}
        self.response = None
        self.last_logged_label = None
        self.last_log_at = -1e9

    def _clear(self):
        self.context = self.last_frame = self.last_at = self.last_sensor = None
        self.context_since = None
        self.evidence.clear()
        self.clean_at = None
        self.phase = self.label = "unknown"
        self.response = None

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
            # A TDP write starts a new evidence interval, but its outcome can
            # be observed if the rest of the context remains identical.
            trial = self.response if self.context and key[:-1] == self.context[:-1] else None
            self._clear()
            self.response = trial
            self.context = key
            self.context_since = now
        gap = self.last_at is not None and not 0 < now - self.last_at <= 2.5
        self.last_at = now
        frame = number(engine_at)
        real, pace = number(sample.get("real")), number(sample.get("pace"))
        fresh = (confirmed and policy_matches and not steam_ui and cap is not None and cap > 0
                 and frame is not None and (self.last_frame is None or frame > self.last_frame)
                 and real is not None and real >= 0 and not gap
                 and (not sample.get("pace_required") or pace is not None))
        if frame is not None and (self.last_frame is None or frame > self.last_frame):
            self.last_frame = frame
        tdp, draw = number(before_tdp), number(sample.get("draw_w"))
        sensor_at = number(sensor_at)
        cpu, gpu = number(sensors.get("cpu_top_core_pct")), number(sensors.get("gpu_busy_pct"))
        sensor_valid = (sensor_at is not None and sensor_at >= self.context_since and 0 <= now-sensor_at <= 3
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
        low = independent and tdp is not None and draw is not None and tdp-draw>=2 and all(c<65 and g<65 and r<.93 and h is not None and h>=2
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
                         probing=bool(status.get("probing")),app=app,monotonic_s=round(now,3),
                         launch_at=round(self.launch_at,3),epoch=sample.get("epoch"),
                         objective=sample.get("objective"),sensor_at=sensor_at,
                         over_budget=number(sample.get("over_budget")),ring_miss=number(sample.get("ring_miss")),
                         temp_c=number(sample.get("temp_c")),ac=sample.get("ac"),dock=sample.get("dock"))
        self._observe_response(now, fresh, before_tdp, real, pace)
        return dict(self.last)

    def _observe_response(self, now, fresh, tdp, real, pace):
        trial = self.response
        if not trial:
            return
        started, expected, old_real, old_pace, rows = trial
        if not fresh or tdp != expected or now-started > 10:
            self.response = None
            self.stats["response:inconclusive"] += 1
            return
        if now-started < 2:
            return
        rows.append((real,pace))
        if len(rows) < 3:
            return
        # Observational result, never evidence of causation.
        new_real = sorted(r for r,_ in rows)[1]
        paces = sorted(p for _,p in rows if p is not None)
        new_pace = paces[1] if len(paces)==3 else None
        gain = new_real-old_real
        label = "improved" if gain>=max(.75,.03*self.last["cap"]) or (
            old_pace is not None and new_pace is not None and new_pace-old_pace>=.025
        ) else "no_observed_gain"
        self.stats["response:"+label]+=1
        self.last["raise_response"] = label
        self.last["response_fps_delta"] = round(gain,3)
        self.response = None

    def diagnostics(self, now):
        """Sparse field records independent of governor writes; no periodic disk polling."""
        if not self.last:
            return []
        rows = []
        if "raise_response" in self.last:
            rows.append(dict(event="raise-response", **self.last))
        if self.label != self.last_logged_label and now-self.last_log_at >= 5:
            rows.append(dict(event="context-transition", **self.last))
            self.last_logged_label = self.label
            self.last_log_at = now
        return rows

    def event(self, kind, fields):
        # Capture actual accepted writes, not attempted changes. Keep bounded.
        if kind in ("governor-tdp","governor-floor","governor-search-rejected",
                    "governor-search-accepted","governor-write-failed"):
            if len(self.pending)<16:
                self.pending.append((kind,dict(fields)))

    def drain(self, *, now=None, observed_tdp=None):
        out=[]
        for kind,fields in self.pending:
            reason=str(fields.get("why",""))
            old,new=number(fields.get("was")),number(fields.get("watts"))
            raise_event=kind=="governor-tdp" and old is not None and new is not None and new>old+.05
            verified_raise = raise_event and number(observed_tdp) is not None and observed_tdp>old+.05
            unsolicited=verified_raise and reason.startswith(("fast-severe","fast-raise","window-failed")) and not self.last.get("probing")
            suggestion="legacy"
            if unsolicited and self.label=="stall_candidate":
                suggestion="review_transient_raise"
            elif kind=="governor-floor" and self.label=="stall_candidate":
                suggestion="review_durable_learning"
            if kind=="governor-tdp":
                self.response = None
                if unsolicited and self.last.get("frame_fresh") and number(now) is not None:
                    self.response=(now,observed_tdp,self.last["real"],self.last["pace"],[])
            out.append(dict(event=kind,reason=reason,was=old,watts=new,observed_tdp=observed_tdp,
                            suggestion=suggestion,**self.last))
            self.stats["event:"+suggestion]+=1
        self.pending.clear()
        return out
