"""GFG Extreme 3.0 service: one tick a second that ties everything together.

  engine status -> rates -> profile -> objective (Autopilot) -> point (pilot) -> policy
  (Coordinator, confirmed by the engine) -> TDP (Governor) -> HUD -> telemetry

Everything that touches the Deck is injected (engine control, TDP actuator, sensors,
battery), so the sandbox runs this same code against a virtual Deck.
"""
from __future__ import annotations

import os
import math
import time
import threading
from typing import Any, Callable, Dict, Optional, Tuple

from .autopilot import Autopilot
from .governor import PowerGovernor
from .flux import attach as flux_sample, configured as flux_configured
from .kng_runtime import configured as configure_kng
from .game_book import GameBook, START_W as CLASS_START_W
from .governor_device import external_display_connected
from . import rates as cadence
from .pilot import PointPilot, ladder
from .policy import Policy, PolicyCoordinator
from .session_stats import SessionStats

GAME_GRACE_S = 10.0   # the QAM or a loading screen does not end a game session
STEAM_APP = 769
DOCK_CHECK_S = 5.0    # an external display (the dock) is looked up this often
POWER_EVERY_S = 2.0   # battery and charger readings
# No game (user, 3.1.1): after a game GFG resets everything and computes nothing. An idle tick
# only reads the engine status (to see the next game) and keeps the idle policy confirmed; the
# sensors shown in the panel are read this often, the full pipeline runs again only for a
# settings change.
IDLE_SENSORS_S = 5.0




class Service:
    def __init__(self, *, settings: Any, ctl: Any, actuator: Any, model: Any, sensors: Any,
                 battery: Callable[[], Dict[str, Any]], clock: Callable[[], float] = time.monotonic,
                 journal: Optional[Callable[..., None]] = None,
                 book: Optional[GameBook] = None, display: Optional[Callable[[], bool]] = None) -> None:
        self._lifecycle_lock = threading.RLock()
        self._stopped = False
        self._stop_complete = False
        self.settings = settings
        self.use_flux = flux_configured(settings)
        self.ctl = ctl
        self.clock = clock
        self.journal = journal
        self.sensors = sensors
        self.battery = battery
        self._power_cache: Optional[Tuple[float, Dict[str, Any]]] = None
        self.coord = PolicyCoordinator(ctl, clock=clock, journal=self._j("policy"))
        self.pilot = PointPilot(clock=clock, journal=self._j("pilot"))
        self.autopilot = Autopilot(clock=clock)
        self.governor = PowerGovernor(actuator, model, clock=clock, journal=self._j("governor"),
            experimental_hpcg=os.environ.get("GFG_EXPERIMENTAL_HPCG", "0").strip() == "1",
            startup_guard=os.environ.get("GFG_STARTUP_GUARD", "1").strip() == "1",
            response_guard=os.environ.get("GFG_RESPONSE_GUARD", "1").strip() == "1",
            recovery_guard=os.environ.get("GFG_RECOVERY_GUARD", "1").strip() == "1",
            kng=configure_kng(settings))
        self.rates = cadence.Rates()
        self.stats = SessionStats()
        self.last_game_at = -1e9
        self.launch_at = None
        self.app = 0
        self.last_policy: Optional[Policy] = None
        self.snapshot: Dict[str, Any] = {}
        self.ticks = 0
        self.book = book if book is not None else GameBook(None)
        self.stable_power_samples={}
        self.stable_power_last=None
        self.warm_starts=set()
        self.display = display if display is not None else external_display_connected
        self.dock = False
        self.dock_at = -1e9
        self.cur = (0, 90, False)          # (app, refresh, dock) of the running session, for the book
        self.noted_point: Optional[tuple] = None
        self.light_dropped = False
        self.last_req: Optional[Dict[str, Any]] = None
        self.idle = False          # reset after the last game and idling: the light tick runs
        self.idle_rev: Any = None  # settings revision the idle snapshot was made with
        self.idle_sensors_at = -1e9
        self._engine_unavailable = False

    def _stable_point(self, refresh: int) -> Optional[int]:
        """The point the Governor locked as stable for this game last time (None: unknown)."""
        model = self.governor.model
        try:
            key=f"app:{self.app}|{refresh}"
            entry = model.get(f"{key}|stable") if model else None
            return int(entry["point"]) if entry and entry.get("point") is not None else None
        except (TypeError, ValueError, KeyError):
            return None

    def _power(self, now: float) -> Dict[str, Any]:
        """Battery and charger, read every POWER_EVERY_S (a glob and a dozen sysfs reads; the
        battery changes slowly and a charger change is still seen within two seconds)."""
        if not self.battery:
            return {}
        if self._power_cache is None or now - self._power_cache[0] >= POWER_EVERY_S or now < self._power_cache[0]:
            self._power_cache = (now, self.battery())
        return self._power_cache[1]

    def _j(self, source: str) -> Optional[Callable[..., None]]:
        if not self.journal:
            return None
        return lambda kind, **f: self.journal(source, kind, **f)

    # ------------------------------------------------------------------ tick
    def tick(self) -> Dict[str, Any]:
        with self._lifecycle_lock:
            if self._stopped:
                return self.snapshot
            return self._tick()

    def _tick(self) -> Dict[str, Any]:
        guard = getattr(self.ctl, "control_guard", None)
        error = guard() if guard else ""
        lease = getattr(self.ctl, "controller_lease", None)
        if error or (lease is not None and not lease.active()):
            self.governor.stop("controller-conflict")
            self.stable_power_last=None

            self.snapshot={**self.snapshot, "controller":error or "Another controller owns Gamescope", "game":False}
            return self.snapshot
        now = self.clock()
        self.ticks += 1
        st = self.ctl.status() or {}
        fresh = bool(st.get("fresh") and st.get("lite_capable"))
        if fresh:
            # Malformed status must follow the normal unavailable-engine
            # restoration path, rather than throw while a cap is owned.
            app_id=st.get("app_id",0)
            refresh_ns=st.get("refresh_ns",0)
            # Coordinator converts protocol fields to integers. Reject
            # corrupted numeric values before touching either controller.
            protocol_valid=all(isinstance(st[k],int) and not isinstance(st[k],bool)
                               and 0<=st[k]<=0xffffffffffffffff
                               for k in ("time_ns","policy","req_multiplier","req_base_fps","req_auto_floor")
                               if k in st)
            if (not isinstance(app_id,int) or isinstance(app_id,bool) or not 0<=app_id<=0xffffffff
                    or not isinstance(refresh_ns,(int,float)) or isinstance(refresh_ns,bool)
                    or not (refresh_ns==0 or 1e6<=refresh_ns<=1e9)
                    or not protocol_valid):
                st={**st,"fresh":False,"engine":"invalid"}
                fresh=False
        if not fresh:
            # A transient status-file gap is not a game exit. Retain the
            # verified actuator limit for up to 3 s, without making a
            # decision from cached counters or changing engine policy.
            if (self.app and self.governor.kng and self.governor.kng.active
                    and self.governor.kng.signature and self.governor.kng.signature[-1]
                    and st.get("engine")=="stale"
                    and now-self.last_game_at<=3.0):
                self.stable_power_last=None
                self.snapshot={**self.snapshot,"time":now,"engine":self._engine_view(st),
                               "live":cadence.live_for({},None),"governor":self.governor.status()}
                return self.snapshot
            if not self._engine_unavailable or self.governor.owned or self.governor.restore_pending:
                self.governor.stop("engine-unavailable")
            if not self._engine_unavailable:
                if self.app: self._end_session("engine-unavailable")
                self.app=0
                self._reset_after_game()
                self.idle=False
                self.last_policy=None
                self.coord=PolicyCoordinator(self.ctl, clock=self.clock, journal=self._j("policy"))
                self._engine_unavailable=True

            self.snapshot={"game":False,"app":0,"engine":self._engine_view(st),"governor":self.governor.status(),"live":cadence.live_for({},None)}
            return self.snapshot
        self._engine_unavailable=False
        rates = self.rates.update(st) if fresh else None
        if fresh and not st.get("steam_ui") and st.get("direct_online") and rates:
            st = dict(st, direct_signal=("matched" if rates.get("direct_matched",0)>0 else
                      "receiving" if rates.get("direct_packets",0)>0 else "optical"))
        live = cadence.live_for(st if fresh else {}, rates)
        app = int(st.get("app_id") or 0) if fresh else 0
        if app and app != STEAM_APP:
            if app != self.app:
                self._end_session("game-change")
                self.app = app
                self.launch_at = now
                self.stats.start(app, now)
            self.last_game_at = now
        game = bool(self.app) and now - self.last_game_at <= GAME_GRACE_S
        if not game and self.app:
            self._end_session("game-exit")
            self.app = 0
            self._reset_after_game()
        if game:
            self.idle=False
        elif self.idle and self.idle_rev==getattr(self.settings,"rev",0):
            return self._idle_tick(now,st,fresh,live)
        data=self.settings.data
        mode=data["mode"]
        enabled=mode!="off"
        objective=mode if enabled else "autopilot"
        if not enabled and self.last_policy is not None and self.last_policy.multiplier != 0:
            self._end_session("disabled")
            self.pilot.reset()
            self.noted_point=None
        elif enabled and game and self.last_policy is not None and self.last_policy.multiplier == 0:
            self.stats.start(self.app,now)
        sensors = self.sensors.sample() if self.sensors else {}
        power = self._power(now)
        temp = sensors.get("temp_c")
        auto_reason = ""
        if objective == "autopilot":
            # Autopilot is its own adaptive mode (it does not switch between Battery, Balanced
            # and Quality); this only tracks the battery and the reason shown in the panel.
            ap = self.autopilot.decide(power, temp)
            auto_reason = ap["reason"]
        # Keep the last measured output rate across brief telemetry gaps in this game.
        refresh = self.cur[1] if self.cur[0] == self.app else 90
        if fresh and st.get("refresh_ns", 0):
            refresh = round(1e9 / st["refresh_ns"])
        response60 = game and enabled and refresh == 60
        effective_fg = "off" if not enabled or not game else "x2" if response60 else "auto"
        if now - self.dock_at >= DOCK_CHECK_S:
            self.dock_at = now
            try:
                self.dock = bool(self.display())
            except OSError:
                pass
        dock = self.dock
        gp = self.book.profile(self.app, refresh, dock) if game else {"class":None,"source":None}
        if game:
            self.cur = (self.app, refresh, dock)

        confirmed = self.coord.engine_runs(self.last_policy, st)
        gov=self.governor
        output_first=bool((gov.flux.enabled or (self.use_flux and "vector_between" in st) or (gov.kng is not None and gov.kng.faulted_key!=f"app:{self.app}|{refresh}"))
                          and objective in ("battery","autopilot") and not dock and refresh==90
                          and not gov.paused and not gov.experimental_hpcg)
        # A higher source rate must be evaluated separately from a Flux
        # power trial. Only classified game flips can start a promotion.
        flux_auto = output_first and objective == "autopilot" and gov.flux.enabled
        can_test = bool(flux_auto and gov.owned and fresh and confirmed and rates
                        and st.get("state") == "active" and not st.get("steam_ui")
                        and st.get("app_id") == self.app
                        and "flip_real" in rates and not rates["flip_unknown"]
                        and not any(rates.get(k) for k in ("flip_cut","unsupported","ring_miss","over_budget"))
                        and live.get("pace") is not None and gov.thermal_ceiling is None
                        and isinstance(temp, (float, int)) and 1 <= temp < 80)
        req=self.pilot.tick({
            "flux_auto":flux_auto, "can_test":can_test, "draw_w":gov.status().get("draw_w"),
            "fg": effective_fg,"objective":objective,"output_first":output_first,
            "refresh":refresh,"game":game,"app":self.app,"engine":st,
            "real":live.get("real"),"pace":live.get("pace"),"confirmed":confirmed,
            "output":live.get("output_lower",live.get("fps")),
            "output_upper":live.get("output_upper",live.get("fps")),
            "pace_required":fresh and st.get("state")=="active" and not st.get("steam_ui"),
            "gpu_busy":sensors.get("gpu_busy_pct"),"cpu_top":sensors.get("cpu_top_core_pct"),
            "autopilot":objective=="autopilot","stable_point":self._stable_point(refresh) if game else None,
            "known_point":(self.book.stable_auto_point(self.app,refresh,dock)
                           if output_first and objective=="autopilot" else gp.get("point")),
            "game_class":gp.get("class"),"dock":dock,
            "low_battery":self.autopilot.low_battery,
            "tdp_w":gov.tdp if gov.owned and not gov.paused else None,"gov_settled":gov.settled(),
            "ceiling_w":gov.ceiling,
            "warm":gov.warm,"at_ceiling":gov.at_ceiling(),
            "settling":gov.is_settling(),
        })
        self.last_req = req if game else None
        if game and self.pilot.measured:
            self.book.note_measure(self.app, refresh, dock, self.pilot.measured, ladder(refresh))
        self.pilot.measured = 0
        if game and self.pilot.light_failed and gp.get("class") == "light" and not self.light_dropped:
            self.book.not_light(self.app, refresh, dock)
            self.light_dropped = True
        policy=Policy(req["multiplier"],req["base_fps"],req["auto_floor"])
        self.coord.want(policy)
        self.last_policy=policy
        coord=self.coord.tick(st)
        gov.enabled=enabled
        locked=req["phase"] in ("locked","fixed") and confirmed
        sample = {
            "game": game, "key": f"app:{self.app}|{refresh}", "objective": objective,
            "cap": req["point"] if locked else 0, "hold_ceiling": req["hold_ceiling"],
            "epoch": coord["epoch"],
            "real": live.get("real"), "pace": live.get("pace"),
            "pace_required": fresh and st.get("state") == "active" and not st.get("steam_ui"),
            "over_budget": (rates or {}).get("over_budget", 0.0), "ring_miss": 0.0, "temp_c": temp,
            "draw_w": gov.status().get("draw_w"),
            "ac": power.get("external_power"),
            "dock": dock, "start_w": CLASS_START_W.get(gp.get("class") or ""),
        }
        # Use the same timestamp/context-bounded rates as FPS. Never count
        # accumulated faults from a previous game or a stale status interval.
        if rates is not None:
            sample["ring_miss"] = rates.get("ring_miss", 0.0)
        if gov.response_guard:
            sample["response_fresh"] = bool(rates is not None and confirmed and st.get("state") == "active" and not st.get("steam_ui"))
        if gov.startup_guard:
            sample.update(launch_at=self.launch_at, launch_app=self.app,
                          startup_fresh=bool(rates is not None and confirmed and st.get("state") == "active" and not st.get("steam_ui")))
        if gov.experimental_hpcg:
            sample["predictive_fresh"] = bool(rates is not None and confirmed and st.get("state") == "active" and not st.get("steam_ui"))
            sample["predictive_context"] = (req.get("multiplier"), st.get("analysis_width"), st.get("analysis_height"), st.get("hdr_enabled"))
        if gov.kng is not None:
            # Do not reuse the previous policy's output or base samples
            # during the acknowledgement of a changed point.
            new_confirmed=self.coord.engine_runs(policy,st) and confirmed
            if output_first and not new_confirmed:
                sample["cap"]=0
            stamp=sensors.get("sampled_at")
            # The native auto protocol uses multiplier=1 as a selector,
            # not the delivered generation ratio. Its confirmed locked
            # base cap defines the effective multiplier.
            mult=req.get("multiplier")
            if mult==1 and locked and req.get("point"):
                mult=refresh/req["point"]
            sample.update(kng_mult=mult,kng_output_control=output_first,
                          kng_output=live.get("output_lower",live.get("fps")),
                          kng_output_upper=live.get("output_upper",live.get("fps")),
                          kng_refresh=refresh,
                          kng_eligible=bool(locked and (new_confirmed or not output_first) and effective_fg and st.get("state")=="active" and not st.get("steam_ui")),
                          kng_fresh=bool(rates is not None and (new_confirmed if output_first else confirmed) and st.get("state")=="active" and not st.get("steam_ui")),
                          kng_cpu=sensors.get("cpu_top_core_pct"),kng_gpu=sensors.get("gpu_busy_pct"),
                          kng_sensor_age=now-stamp if isinstance(stamp,(int,float)) else None,
                          kng_launch_at=self.launch_at)
        # One acquisition per mode/launch, never on every point switch.
        warm_key=(self.app,refresh,dock,objective)
        if output_first and gov.kng and sample.get("kng_eligible") and warm_key not in self.warm_starts:
            sample["kng_start_w"]=self.book.stable_start(self.app,refresh,dock,objective,int(sample["cap"]))
            # Never apply an old session hint late in gameplay; keep it
            # available through initial missing/unstable measurements.
            if self.launch_at is not None and now-self.launch_at>30.:
                self.warm_starts.add(warm_key)
                sample.pop("kng_start_w",None)
        if gov.flux.enabled or (self.use_flux and "vector_between" in st and "flip_ontime" in st):
            flux_sample(sample, st, rates, live, refresh, locked and
                        self.coord.engine_runs(policy, st) and st.get("app_id")==self.app)
        if flux_auto and req["phase"] == "trial":
            sample["climb_target"] = req["trial_cap"]
            sample["climb_ready"] = can_test and not gov.is_settling()
        g = gov.tick(sample)
        if (output_first and sample.get("kng_eligible") and sample.get("kng_fresh")
                and g.get("implementation")=="kng"):
            real=sample.get("real");out=sample.get("kng_output")
            hint=sample.get("kng_start_w")
            if (isinstance(real,(int,float)) and math.isfinite(real) and isinstance(out,(int,float)) and math.isfinite(out)
                    and real>=sample["cap"]-.5 and out>=88/90*refresh
                    and (hint is None or gov.kng.last_reason=="output-warm-start"
                         or (gov.tdp is not None and gov.tdp<=max(hint,gov._top()-3. if objective=="autopilot" else 0)+.05))):
                self.warm_starts.add(warm_key)
        self._sample_stable_power(now,sample,g,req,refresh,dock)
        if game and enabled and g.get("stable") and req["point"]:
            mark = (self.app, refresh, dock, req["point"], g.get("tdp_w"))
            if mark != self.noted_point:
                self.noted_point = mark
                self.book.note_point(self.app, refresh, dock, req["point"], g.get("tdp_w"), ladder(refresh)[-1])
        if game and enabled:
            self.stats.add(now, output=live.get("fps"), real=live.get("real"), tdp=g.get("tdp_w"),
                           draw=g.get("draw_w"), reference_w=g.get("ceiling_w"), temp_c=temp,
                           stuttering=(live.get("pace") is not None and live["pace"] < 0.97), hot=(temp or 0) >= 85,
                           mode=objective)
        self.snapshot = {
            "time": now, "game": game, "app": self.app, "mode": mode, "objective": objective,
            "autopilot_reason":auto_reason,"refresh":refresh,"engine":self._engine_view(st),
            "live":live,"pilot":req,"policy":coord,"governor":g,"game_profile":gp,"dock":dock,
            "sensors":sensors,"power":power,
        }
        if not game and self._idle_ready():
            self.idle, self.idle_rev = True, getattr(self.settings, "rev", 0)
            self.idle_sensors_at = now
        return self.snapshot

    def _reset_after_game(self) -> None:
        """The game is gone: nothing of it is kept in memory (the book and the model have it)."""
        self.pilot.reset()
        self.pilot.context = None
        self.autopilot.reset()
        self.rates = cadence.Rates()
        self.noted_point = None
        self.cur = (0, 90, self.dock)

    def _idle_ready(self) -> bool:
        """Everything handed back to the player: TDP, CPU and GPU clocks."""
        g = self.governor
        return not g.owned and not g.restore_pending

    def _idle_tick(self, now: float, st: Dict[str, Any], fresh: bool, live: Dict[str, Any]) -> Dict[str, Any]:
        if self.last_policy is not None:
            self.coord.want(self.last_policy)
        coord = self.coord.tick(st)
        snap = dict(self.snapshot)
        snap.update({"time": now, "engine": self._engine_view(st), "live": live, "policy": coord, "idle": True})
        if now - self.idle_sensors_at >= IDLE_SENSORS_S:
            self.idle_sensors_at = now
            snap["sensors"] = self.sensors.sample() if self.sensors else {}
            snap["power"] = self.battery() if self.battery else {}
        self.snapshot = snap
        return snap

    @staticmethod
    def _engine_view(st: Dict[str, Any]) -> Dict[str, Any]:
        keys = ("lite_capable","flip_real","flip_gen","flip_repeat","flip_cut","flip_unknown","flip_missed","flip_uneven","over_budget","degrade","ring_miss","bypass","source_late","engine","fresh","state","multiplier","cap_fps","base_fps","auto","auto_floor","gpu_us_avg","gpu_analysis_us_avg","analysis_pairs","last_problem","steam_ui","width","height","output_height","message","transfer","hdr_enabled")
        keys += ("direct_online","direct_packets","direct_checked","direct_matched","vector_between",
                 "direct_signal","input_source","input_retimed","pulse_joint_uses","flip_ontime","time_ns")
        return {k: st.get(k) for k in keys if k in st}

    def _sample_stable_power(self,now,sample,g,req,refresh,dock):
        # Exclude every unconfirmed policy, warm/thermal episode, unstable
        # clock transition, unknown FPS, and active/failed experiment.
        cap=sample.get("cap")
        out=sample.get("kng_output")
        real=sample.get("real")
        watts=g.get("tdp_w")
        temp=sample.get("temp_c")
        good=(sample.get("kng_output_control") and sample.get("kng_eligible")
              and sample.get("kng_fresh") and g.get("implementation")=="kng"
              and g.get("owned") and not g.get("paused") and not g.get("probing")
              and not g.get("warm") and g.get("thermal_ceiling_w") is None
              and req.get("phase")=="locked" and cap in (30,35,40,45)
              and all(isinstance(v,(int,float)) and math.isfinite(v) for v in (out,real,watts,temp))
              and out>=88/90*refresh and real>=cap-.5 and 4<=watts<=15 and temp<80
              and now-self.governor.changed_at>=4
              and not sample.get("ring_miss") and not sample.get("over_budget"))
        if not good:
            self.stable_power_last=None
            return
        key=(self.app,refresh,dock,sample["objective"],int(cap))
        bucket=int(round(watts*10))
        previous=self.stable_power_last
        self.stable_power_last=(key,bucket,now)
        # A second consecutive good reading at the same actual limit.
        # At most one observation per second, never fill a telemetry gap.
        if previous is None or previous[:2]!=(key,bucket) or not .55<=now-previous[2]<=1.8:return
        hist=self.stable_power_samples.setdefault(key,{})
        hist[bucket]=hist.get(bucket,0)+1

    def _end_session(self, reason: str) -> None:
        self.book.remember_stable_power(self.stable_power_samples)
        # A KNG fault is scoped to the current session, not a permanent
        # blacklist of this app. Never clear it during a transient tick.
        if self.governor.kng is not None and reason in ("game-change","game-exit","engine-unavailable","disabled","unload"):
            self.governor.kng.faulted_key=None
        self.stable_power_samples={}
        self.stable_power_last=None
        self.warm_starts.clear()
        summary = self.stats.finish()
        if summary and self.cur[0] == self.app:
            self.book.end_session(*self.cur, summary)
        self.light_dropped = False
        if summary and self.journal:
            self.journal("service", "session-summary", app=self.app, **summary)

    def stop(self) -> None:
        with self._lifecycle_lock:
            if getattr(self, "_stop_complete", False):
                return
            self._stopped = True
            self._stop()
            self._stop_complete = True

    def _disable_generation(self):
        st = self.ctl.status()
        if st.get("fresh") and st.get("lite_capable"):
            self.ctl.set_var("kfg_multiplier", 0)
            self.ctl.set_var("kfg_base_fps", 0)

    def _stop(self) -> None:
        """Release TDP, disable FG, and retain engine ownership until recovery."""
        actions=[lambda:self._end_session("unload"),lambda:self.governor.stop("unload")]
        if self.last_policy is not None:
            actions.append(self._disable_generation)
        errors = []
        for action in actions:
            try:
                action()
            except Exception as error:
                errors.append(error)
        if not self._idle_ready():
            errors.append(RuntimeError("Power restoration remains pending"))
        if errors:
            raise RuntimeError("Service restoration failed: " + "; ".join(map(str, errors))) from errors[0]
