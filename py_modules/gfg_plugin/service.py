"""GFG Extreme 3.0 service: one tick a second that ties everything together.

  engine status -> rates -> profile -> objective (Autopilot) -> point (pilot) -> policy
  (Coordinator, confirmed by the engine) -> TDP (Governor) -> HUD -> telemetry

Everything that touches the Deck is injected (engine control, TDP actuator, sensors,
battery), so the sandbox runs this same code against a virtual Deck.
"""
from __future__ import annotations

import time
import threading
import subprocess
from typing import Any, Callable, Dict, Optional, Tuple

from . import filters
from .autopilot import Autopilot
from .benchmark_session import BenchmarkSession
from .governor import PowerGovernor
from .flux import attach as flux_sample, configured as flux_configured
from .filter_budget import FilterBudget, shed
from .game_book import GameBook, START_W as CLASS_START_W
from .governor_device import external_display_connected
from .lease import ExperimentLease
from .kedavra import hud as hudmod
from .pilot import PointPilot, ladder
from .policy import Policy, PolicyCoordinator
from .session_stats import SessionStats
from .split_control import SplitControl
from .boost import Boost
from .gpu_clock_control import GpuClockControl

GAME_GRACE_S = 10.0   # the QAM or a loading screen does not end a game session
STEAM_APP = 769
HDR_RESEND_S = 10.0
DOCK_CHECK_S = 5.0    # an external display (the dock) is looked up this often
POWER_EVERY_S = 2.0   # battery and charger readings
# No game (user, 3.1.1): after a game GFG resets everything and computes nothing. An idle tick
# only reads the engine status (to see the next game) and keeps the idle policy confirmed; the
# sensors shown in the panel are read this often, the full pipeline runs again only for a
# settings change.
IDLE_SENSORS_S = 5.0


from .resolution import ResolutionController


class Service:
    def __init__(self, *, settings: Any, ctl: Any, actuator: Any, model: Any, sensors: Any,
                 battery: Callable[[], Dict[str, Any]], hud: Optional[Any] = None,
                 hud_path: str = "", clock: Callable[[], float] = time.monotonic,
                 journal: Optional[Callable[..., None]] = None, telemetry: Optional[Any] = None,
                 split: Optional[SplitControl] = None, gclock: Optional[GpuClockControl] = None,
                 book: Optional[GameBook] = None, display: Optional[Callable[[], bool]] = None,
                 boost: Optional[Boost] = None) -> None:
        self._lifecycle_lock = threading.RLock()
        self._stopped = False
        self._stop_complete = False
        self.settings = settings
        self.use_flux = flux_configured(settings)
        self.ctl = ctl
        self.clock = clock
        self.resolution = ResolutionController(settings, ctl, clock)
        self.journal = journal
        self.telemetry = telemetry
        self.sensors = sensors
        self.battery = battery
        self._power_cache: Optional[Tuple[float, Dict[str, Any]]] = None
        self.hud = hud
        self.hud_path = hud_path
        self.coord = PolicyCoordinator(ctl, clock=clock, journal=self._j("policy"))
        self.pilot = PointPilot(clock=clock, journal=self._j("pilot"))
        self.autopilot = Autopilot(clock=clock)
        self.governor = PowerGovernor(actuator, model, clock=clock, journal=self._j("governor"))
        self.split = split
        self.gclock = gclock
        self.lease = ExperimentLease(clock=clock, journal=self._j("lease"))
        self.fbudget = FilterBudget(clock=clock, journal=self._j("filters"))
        self.rates = hudmod.Rates()
        self.stats = SessionStats()
        self.last_game_at = -1e9
        self.optimizer = None
        self.app = 0
        self.last_policy: Optional[Policy] = None
        self.snapshot: Dict[str, Any] = {}
        self.ticks = 0
        self.hdr_off_sent = -1e9   # HDR output switched off: when hdr_enabled 0 was last sent
        self.hdr_error = ""        # the last HDR switch failure, journalled once
        self.book = book if book is not None else GameBook(None)
        self.display = display if display is not None else external_display_connected
        self.dock = False
        self.dock_at = -1e9
        self.cur = (0, 90, False)          # (app, refresh, dock) of the running session, for the book
        self.noted_point: Optional[tuple] = None
        self.sr_mode = 'off'
        self.light_dropped = False
        self.boost = boost
        if boost is not None:
            boost.coord = self.coord
        self.last_req: Optional[Dict[str, Any]] = None
        self.idle = False          # reset after the last game and idling: the light tick runs
        self.idle_rev: Any = None  # settings revision the idle snapshot was made with
        self.benchmark = BenchmarkSession(self)
        self.idle_sensors_at = -1e9

    def _stable_point(self, refresh: int) -> Optional[int]:
        """The point the Governor locked as stable for this game last time (None: unknown)."""
        model = self.governor.model
        try:
            key = f"app:{self.app}|{refresh}" + ("|sr-light" if self.sr_mode == "light" else "")
            entry = model.get(f"{key}|stable") if model else None
            return int(entry["point"]) if entry and entry.get("point") is not None else None
        except (TypeError, ValueError, KeyError):
            return None

    def _hdr_output(self, on: bool, fresh: bool, now: float) -> None:
        """HDR output off: Gamescope's hdr_enabled 0, sent again every 10 s because Steam sets it
        back from its own setting; switched on again, it goes back to 1 once."""
        if not fresh:
            return
        try:
            # The time is taken before the call: a failing gamescopectl is retried every 10 s,
            # not every tick (3.0.10 journalled 5000 failures in an hour).
            if not on and now - self.hdr_off_sent >= HDR_RESEND_S:
                self.hdr_off_sent = now
                self.ctl.set_var("hdr_enabled", 0)
                self.hdr_error = ""
            elif on and self.hdr_off_sent > -1e9:
                self.hdr_off_sent = -1e9
                self.ctl.set_var("hdr_enabled", 1)
                self.hdr_error = ""
        except Exception as exc:
            if self.journal and str(exc) != self.hdr_error:
                self.journal("service", "hdr-output-failed", error=str(exc))
            self.hdr_error = str(exc)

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
            try:
                return self._tick()
            except Exception:
                if self.optimizer: self.optimizer.stop()
                raise

    def _tick(self) -> Dict[str, Any]:
        guard = getattr(self.ctl, "control_guard", None)
        error = guard() if guard else ""
        if error:
            if self.optimizer: self.optimizer.stop()
            actions = [lambda: self.benchmark.abort(error), lambda: self.governor.stop("controller-conflict")]
            if self.boost: actions.insert(0, lambda: self.boost.stop(restore=False))
            if self.split: actions.append(self.split.stop)
            if self.gclock: actions.append(self.gclock.stop)
            if self.hud: actions.append(lambda: self.hud.tick(False,None))
            for action in actions:
                try: action()
                except Exception: pass  # Undo journals remain available for retry.
            self.snapshot={**self.snapshot, "controller":error, "policy":{"state":"conflict","message":error},
                           "engine":self._engine_view(self.ctl.status())}
            return self.snapshot
        lease = getattr(self.ctl, "controller_lease", None)
        if lease is not None and not lease.active():
            if self.boost:
                self.boost.stop(restore=False)
            return {**self.snapshot, "controller": "Another GFG instance owns Gamescope"}
        now = self.clock()
        self.ticks += 1
        st = self.ctl.status() or {}
        fresh = bool(st.get("fresh"))
        rates = self.rates.update(st) if fresh else None
        if not fresh:
            self.rates.prev = None
        if fresh and not st.get("steam_ui") and st.get("direct_online") and rates:
            st = dict(st, direct_signal=("matched" if rates.get("direct_matched",0)>0 else
                      "receiving" if rates.get("direct_packets",0)>0 else "optical"))
        live = hudmod.live_for(st if fresh else {}, rates)
        app = int(st.get("app_id") or 0) if fresh else 0
        if self.boost and (not fresh or st.get("steam_ui") or app != self.app):
            self.boost.stop()
        if app and app != STEAM_APP:
            if app != self.app:
                self._end_session("game-change")
                self.app = app
                self.stats.start(app, now)
            self.last_game_at = now
        game = bool(self.app) and now - self.last_game_at <= GAME_GRACE_S
        if not game and self.app:
            if self.optimizer: self.optimizer.stop()
            self._end_session("game-exit")
            self.app = 0
            self._reset_after_game()
        core = self.settings.core_for(self.app)
        sr_mode = "light" if core["super_resolution"] else "off"  # historical SEP6 measurement key
        sr_light = sr_mode == "light"
        # A selected model is not a measured model. Do not seed or learn a
        # power point from a fallback or from the previous pipeline.
        sr_pending = bool(game and (
            (not st.get("sr_single_capable") or st.get("sr_model_active") != "sep6" or not st.get("sr_active"))
            if sr_mode != "off" else
            (st.get("sr_model_active") in ("sep6", "light", "ultra") or st.get("sr_active") is True)))
        sr_changed = sr_mode != self.sr_mode
        if sr_changed:
            if game:
                self._end_session("sr-model-change")
                self.stats.start(self.app, now)
                self.pilot.reset()
                self.last_req = None
                self.noted_point = None
                self.rates.prev = None
                if self.boost: self.boost.stop()
                if self.split: self.split.stop()
                if self.gclock: self.gclock.stop()
            self.sr_mode = sr_mode
        if sr_pending or sr_changed:
            self.rates.prev = None
            rates = None
            live = {**live, "real": None, "pace": None}
        if fresh and st.get("blade_capable") and "blade_enabled" in st:
            desired = core["blade"]
            if bool(st["blade_enabled"]) != desired:
                try:
                    self.ctl.set_var("kfg_blade", int(desired))
                except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
                    if self.journal:
                        self.journal("service", "blade-restore", error=str(exc))
        try:
            self.resolution.tick(self.app if game else 0, st)
        except (OSError, RuntimeError) as error:
            self.resolution.message = str(error)
        if game:
            self.idle = False
        elif self.idle and self.idle_rev == getattr(self.settings, "rev", 0):
            return self._idle_tick(now, st, fresh, live)

        data = self.settings.data
        self._hdr_output(bool(data["engine"].get("hdr_output", True)), fresh, now)
        profile_key, profile = self.settings.profile_for(self.app)
        # Independent SR Focus override, without changing saved standalone profiles.
        profile = {**profile, "filters": filters.for_sr(profile["filters"], core["super_resolution"], core["sr_focus"])}
        sensors = self.sensors.sample() if self.sensors else {}
        power = self._power(now)
        temp = sensors.get("temp_c")
        objective = profile["objective"]
        auto_reason = ""
        if objective == "autopilot":
            # Autopilot is its own adaptive mode (it does not switch between Battery, Balanced
            # and Quality); this only tracks the battery and the reason shown in the panel.
            ap = self.autopilot.decide(data["autopilot"]["preference"], power, temp)
            auto_reason = ap["reason"]
        # Keep the last measured output rate across brief telemetry gaps in this game.
        refresh = self.cur[1] if self.cur[0] == self.app else 90
        if fresh and st.get("refresh_ns", 0):
            refresh = round(1e9 / st["refresh_ns"])
        response60 = game and refresh == 60 and profile["fg"] in ("auto", "x2")
        effective_fg = "x2" if response60 else profile["fg"]
        if now - self.dock_at >= DOCK_CHECK_S:
            self.dock_at = now
            try:
                self.dock = bool(self.display())
            except OSError:
                pass
        dock = self.dock
        try:
            benchmarking = self.benchmark.tick(st, profile, sensors, power, refresh, dock, now)
        except Exception:
            self.benchmark.abort("Benchmark operation failed; restoring settings")
            raise
        if self.optimizer:
            enabled = data["power"].get("optimizer", True)
            reason = "Disabled" if not enabled else "Paused for benchmark" if benchmarking else "Waiting for game"
            self.optimizer.tick(self.app if game and enabled and not benchmarking else 0, now,
                                st.get("native_frame_ms") or [], st.get("cap_fps") or profile.get("base_fps") or 0,
                                sample=fresh and not st.get("steam_ui") and app == self.app, inactive_reason=reason,
                                on_battery=power.get("external_power") is False and power.get("discharging") is True)
        if benchmarking:
            if self.hud is not None:
                self.hud.tick(True, st, {"benchmark": self.benchmark.status(), "sr_requested": core["super_resolution"]},
                              data["hud"]["position"], data["hud"]["detail"])
            self.snapshot = {**self.snapshot, "optimizer": self.optimizer.status if self.optimizer else {}, "engine": self._engine_view(st), "benchmark": self.benchmark.status(), "live": live}
            return self.snapshot
        gp = self.book.profile(self.app, refresh, dock, self.sr_mode) if game else {"class": None, "source": None}
        bench_key=f"{self.app}:{objective}:{refresh}:{int(dock)}:{power.get('external_power')}" + (":sr-light" if sr_light else "")
        seed=self.settings.data.get("benchmarks",{}).get(bench_key,{})
        seed_ctx = seed.get("context") or {}
        accepted = bool(seed.get("user_accepted") and seed.get("applicable"))
        verified = bool(seed.get("passed") and seed.get("fg_verified"))
        current = accepted or (verified and time.time()-seed.get("created",0)<86400)
        same_game_mode = (seed_ctx.get("app")==self.app and seed_ctx.get("mode")==objective
                          and seed_ctx.get("refresh")==refresh and seed_ctx.get("dock")==dock
                          and seed_ctx.get("ac")==power.get("external_power"))
        same_image = (seed_ctx.get("post")==filters.to_post(profile['filters'])
                      and seed_ctx.get("hdr")==st.get("transfer")
                      and seed_ctx.get("sr") is core["super_resolution"]
                      and bool(seed_ctx.get("sr_light")) == sr_light and not sr_pending
                      and seed_ctx.get("blade") is core["blade"]
                      and seed_ctx.get("fg")==profile["fg"])
        point=seed.get("target")
        tdp=seed.get("tdp")
        if (current and same_game_mode and same_image
                and (not response60 or point == 30)
                and (not seed_ctx.get("response60") or response60)
                and isinstance(point,(int,float)) and point>0
                and isinstance(tdp,(int,float)) and tdp>0):
            gp={**gp,"point":round(point)}
        else:
            seed={}
        if game:
            self.cur = (self.app, refresh, dock)

        confirmed = self.coord.engine_runs(self.last_policy, st) and not sr_pending
        gov = self.governor
        # A camera-turn boost (3.1.1) and the 2 s after it are not the point's readings: the pilot
        # and the Governor keep what they had.
        boosting = bool(game and not response60 and self.boost is not None and self.boost.busy(now) and self.last_req is not None)
        # A camera turn suspends normal analysis, but not a pending power rollback.
        # Abort a periodic search before consuming boost-contaminated telemetry.
        if boosting and (gov.search_probe or gov.acquisition_restore is not None or gov.restore_pending):
            gov.interrupt_search(now, temp)
        if boosting and gov.flux.enabled:
            # A camera boost can last longer than the entire validation interval.
            # Suspend the observer and resolve any in-flight reduction first.
            if gov.flux.trial:
                gov.flux.prepare(gov, {"experiment":True}, now, temp, objective, 85.)
            else:
                gov.flux.rows.clear()
        req = self.last_req if boosting else self.pilot.tick({
            "fg": effective_fg, "base_fps": profile["base_fps"], "objective": objective,
            "refresh": refresh, "game": game, "app": self.app, "engine": st,
            "real": live.get("real"), "pace": live.get("pace"), "confirmed": confirmed,
            "pace_required": fresh and st.get("state") == "active" and not st.get("steam_ui"),
            "gpu_busy": sensors.get("gpu_busy_pct"), "cpu_top": sensors.get("cpu_top_core_pct"),
            "autopilot": objective == "autopilot", "stable_point": self._stable_point(refresh) if game else None,
            "known_point": gp.get("point"), "benchmark_point": round(seed["target"]) if seed else None,
            "benchmark_applied": bool(seed), "game_class": gp.get("class"), "dock": dock,
            "low_battery": self.autopilot.low_battery or data["autopilot"]["preference"] == "battery",
            "above_x3": data["engine"].get("above_x3", False),
            # Only a TDP the Governor manages is a power reading for the pilot: paused (the player's own
            # TDP) Autopilot must still climb when the game gets lighter (Deck report 3.0.7).
            "tdp_w": gov.tdp if gov.owned and not gov.paused else None, "gov_settled": gov.settled(), "warm": gov.warm,
            "at_ceiling": gov.at_ceiling(), "settling": bool(gov.flux.trial is not None or gov.search_probe or gov.acquisition_restore is not None or gov.restore_pending or (self.split and self.split.settling()) or (self.gclock and self.gclock.settling())),
        })
        self.last_req = req if game else None
        if game and self.pilot.measured:
            self.book.note_measure(self.app, refresh, dock, self.pilot.measured, ladder(refresh), self.sr_mode)
        self.pilot.measured = 0
        if game and self.pilot.light_failed and gp.get("class") == "light" and not self.light_dropped:
            self.book.not_light(self.app, refresh, dock, self.sr_mode)
            self.light_dropped = True
        # Reduce optional GPU passes only when they are in use. Keep the selected look.
        cfg = profile["filters"]
        steps = ladder(refresh)
        above_x3 = steps[2] if len(steps) > 2 else steps[-1]
        budget = self.fbudget.tick(
            app=self.app, active=bool(game and req["multiplier"] and objective != "quality"
                                      and (cfg["aa"] != "none" or (not cfg["focus"] and cfg["sharpen"] != "none"))),
            gpu_busy=sensors.get("gpu_busy_pct"),
            starved=bool(req["phase"] in ("locked", "fixed") and (0 < req["point"] < above_x3 or not self.pilot.holds)))
        policy = Policy(req["multiplier"], req["base_fps"], filters.to_post(shed(cfg, budget)),
                        self.hud_path, req["auto_floor"], bool(data["engine"]["hdr"]))
        self.coord.want(policy)
        self.last_policy = policy
        if self.boost is not None:
            eng = data["engine"]
            self.boost.configure(
                enabled=bool(game and fresh and app == self.app and not st.get("steam_ui")
                             and not response60 and eng.get("boost") and req["phase"] in ("locked", "fixed")),
                mult=eng.get("boost_mult", 1.5), refresh=refresh, wanted=policy,
                headroom=Boost.estimate_headroom(refresh, live.get("real"), sensors.get("gpu_busy_pct"),
                                                 st.get("gpu_us_avg"), st.get("gpu_analysis_us_avg")))
        coord = self.coord.tick(st)

        gov.enabled = bool(data["power"]["enabled"])
        locked = req["phase"] in ("locked", "fixed") and confirmed
        split_status: Dict[str, Any] = {}
        if self.split is not None:
            gs = gov.status()
            split_status = self.split.tick({
                "enabled": bool(data["power"]["split"]), "game": game, "app": f"app:{self.app}",
                "steady": bool(locked and not boosting and gs.get("owned") and gov.settled() and not (self.gclock and (self.gclock.owned or getattr(getattr(self.gclock, "gpu", None), "phase", "idle") == "restore-pending"))),
                "menu": bool(st.get("steam_ui")), "point": req["point"], "real": live.get("real"),
                "sensors": sensors, "draw_w": gs.get("draw_w"), "tdp_w": gs.get("tdp_w")})
        gclock_status: Dict[str, Any] = {}
        if self.gclock is not None:
            gs = gov.status()
            gclock_status = self.gclock.tick({
                "enabled": bool(data["power"]["gpu_clock"]), "game": game, "app": f"app:{self.app}",
                "steady": bool(locked and not boosting and gs.get("owned") and gov.settled()),
                "other_busy": bool(self.split and (self.split.cpu.owned or self.split.settling())),
                "menu": bool(st.get("steam_ui")), "point": req["point"], "real": live.get("real"),
                "sensors": sensors, "draw_w": gs.get("draw_w")})
        sample = {
            "game": game, "key": f"app:{self.app}|{refresh}" + ("|sr-light" if sr_light else ""), "objective": objective,
            "cap": req["point"] if locked else 0, "hold_ceiling": req["hold_ceiling"] or sr_pending,
            # A CPU clock change (Power Split) restarts the TDP windows like a new policy does.
            "epoch": (coord["epoch"], self.split.changes if self.split else 0, self.gclock.changes if self.gclock else 0, sr_mode, sr_pending),
            "real": live.get("real"), "pace": live.get("pace"),
            "pace_required": fresh and st.get("state") == "active" and not st.get("steam_ui"),
            "kms_active": fresh and st.get("state") == "active" and not st.get("steam_ui")
                          and ("flip_ontime" in st or "flip_ns" in st),
            "cut_repeat": (rates or {}).get("flip_cut", 0.0),
            "probe_active": bool((self.split and self.split.settling()) or (self.gclock and self.gclock.settling())),
            "over_budget": (rates or {}).get("over_budget", 0.0), "ring_miss": 0.0, "temp_c": temp,
            "draw_w": gov.status().get("draw_w"),
            "ac": power.get("external_power"),
            "experiment": bool((self.optimizer and now < self.optimizer.settle) or (self.split and self.split.settling()) or (self.gclock and self.gclock.settling())),
            "benchmark_seed": bool(seed), "benchmark_applied": bool(seed),
            "dock": dock, "start_w": seed.get("tdp") or CLASS_START_W.get(gp.get("class") or ""),
        }
        # Use the same timestamp/context-bounded rates as FPS. Never count
        # accumulated faults from a previous game or a stale status interval.
        if rates is not None:
            sample["ring_miss"] = rates.get("ring_miss", 0.0)
        if gov.flux.enabled or (self.use_flux and "vector_between" in st and "flip_ontime" in st):
            sample["manual"] = effective_fg != "auto" or bool(seed)
            flux_sample(sample, st, rates, live, refresh, locked and
                        self.coord.engine_runs(policy, st) and st.get("app_id")==self.app)
        g = gov.status() if boosting else gov.tick(sample)
        if game and not sr_pending and g.get("stable") and req["point"]:
            mark = (self.app, refresh, dock, req["point"], g.get("tdp_w"))
            if mark != self.noted_point:
                self.noted_point = mark
                self.book.note_point(self.app, refresh, dock, req["point"], g.get("tdp_w"), ladder(refresh)[-1], self.sr_mode)
        lease = self.lease.observe({"tdp": bool(g.get("probing")) and game,
                                    "cpu": bool(self.split and self.split.settling()),
                                    "gpu": bool(self.gclock and self.gclock.settling())})

        hours = self._hours_left(power)
        hud_cfg = data["hud"]
        if self.hud is not None:
            # Not managed (paused, or Governor off): the HUD still shows the TDP the Deck runs at.
            extra = {"sr_requested": core["super_resolution"], "tdp_w": g.get("tdp_w") if g.get("owned") else g.get("observed_tdp_w"), "draw_w": g.get("draw_w"),
                     "ceiling_w": g.get("ceiling_w"), "temp_c": temp, "managing": g.get("managing"),
                     "battery": {**power, "hours_left": hours}, "benchmark": self.benchmark.status()}
            try:
                self.hud.tick(bool(hud_cfg["enabled"]) and game, st if fresh else None, extra,
                              hud_cfg["position"], hud_cfg["detail"])
            except OSError:
                pass
        if game:
            self.resolution.observe(st, live, sensors, req.get("point") or st.get("cap_fps") or refresh,
                                    budget=g.get("tdp_w"), external=power.get("external_power"))
            self.stats.add(now, output=live.get("fps"), real=live.get("real"), tdp=g.get("tdp_w"),
                           draw=g.get("draw_w"), reference_w=g.get("ceiling_w"), temp_c=temp,
                           stuttering=(live.get("pace") is not None and live["pace"] < 0.97), hot=(temp or 0) >= 85,
                           mode=objective)
        self.snapshot = {
            "time": now, "game": game, "app": self.app, "profile": profile_key, "profile_name": profile["name"],
            "fg": profile["fg"], "objective": objective, "objective_setting": profile["objective"],
            "sr_message": self.resolution.message, "autopilot_reason": auto_reason, "refresh": refresh, "engine": self._engine_view(st),
            "optimizer": self.optimizer.status if self.optimizer else {}, "live": live, "pilot": req, "policy": coord, "governor": g, "split": split_status, "gpu_clock": gclock_status,
            "lease": lease, "filter_budget": self.fbudget.status(), "game_profile": gp, "dock": dock,
            "boost": self.boost.status() if self.boost is not None else None,
            "sensors": sensors, "power": power,
            "filters": filters.summary(profile["filters"]),
        }
        if self.telemetry is not None and game:
            self.telemetry.sample({"t": round(time.time(), 1), "app": self.app, "fps": live.get("fps"),
                                   "real": live.get("real"), "pace": live.get("pace"), "point": req["point"],
                                   "phase": req["phase"], "objective": objective, "tdp": g.get("tdp_w"),
                                   "draw": g.get("draw_w"), "temp": temp, "policy": coord["state"],
                                   "mult": st.get("multiplier"), "cap": st.get("cap_fps"), "hz": refresh,
                                   "ceiling": g.get("ceiling_w"), "cpu": sensors.get("cpu_top_core_pct"),
                                   "gpu": sensors.get("gpu_busy_pct"), "gpu_mhz": sensors.get("gpu_clock_mhz"),
                                   "fan": sensors.get("fan_rpm"), "bat": power.get("percent"),
                                   "ac": power.get("external_power"), "hours": None if hours is None else round(hours, 2),
                                   "cpu_cap_khz": split_status.get("cap_khz"), "gpu_limit_mhz": gclock_status.get("limit_mhz")})
            self.telemetry.engine(st)
        if not game and self._idle_ready():
            self.idle, self.idle_rev = True, getattr(self.settings, "rev", 0)
            self.idle_sensors_at = now
        return self.snapshot

    def _reset_after_game(self) -> None:
        """The game is gone: nothing of it is kept in memory (the book and the model have it)."""
        self.pilot.reset()
        self.pilot.context = None
        self.autopilot.reset()
        self.fbudget.tick(app=None, active=False, gpu_busy=None, starved=False)
        self.rates = hudmod.Rates()
        self._drain = None
        self.noted_point = None
        self.cur = (0, 90, self.dock)

    def _idle_ready(self) -> bool:
        """Everything handed back to the player: TDP, CPU and GPU clocks."""
        g = self.governor
        return (not g.owned and not g.restore_pending and not (self.split and (self.split.cpu.owned or getattr(self.split.cpu, "restore_pending", False)))
                and not (self.gclock and (self.gclock.owned or getattr(getattr(self.gclock, "gpu", None), "phase", "idle") == "restore-pending")))

    def _idle_tick(self, now: float, st: Dict[str, Any], fresh: bool, live: Dict[str, Any]) -> Dict[str, Any]:
        self._hdr_output(bool(self.settings.data["engine"].get("hdr_output", True)), fresh, now)
        if self.last_policy is not None:
            self.coord.want(self.last_policy)
        coord = self.coord.tick(st)
        snap = dict(self.snapshot)
        snap.update({"optimizer": self.optimizer.status if self.optimizer else {}, "time": now, "engine": self._engine_view(st), "live": live, "policy": coord, "idle": True})
        if now - self.idle_sensors_at >= IDLE_SENSORS_S:
            self.idle_sensors_at = now
            snap["sensors"] = self.sensors.sample() if self.sensors else {}
            snap["power"] = self.battery() if self.battery else {}
        self.snapshot = snap
        return snap

    def _hours_left(self, power: Dict[str, Any]) -> Optional[float]:
        """Hours to empty from a smoothed discharge power (None on AC or without readings)."""
        e, w = power.get("energy_uwh"), power.get("power_uw")
        if not power.get("discharging") or not isinstance(e, (int, float)) or not isinstance(w, (int, float)) or w <= 0:
            self._drain = None
            return None
        prev = getattr(self, "_drain", None)
        self._drain = w if prev is None else prev + 0.08 * (w - prev)
        return e / self._drain

    @staticmethod
    def _engine_view(st: Dict[str, Any]) -> Dict[str, Any]:
        keys = ("flip_ns", "flip_ontime", "sr_single_capable", "sr_model_active", "sr_path_reason", "sr_reconstruction_frames", "sr_gpu_over_budget", "gpu_sr_us_last", "gpu_focus_chain_us_last", "gpu_blade_us_last", "sr_active", "focus_active", "filtered_reuse", "flip_real","flip_gen","flip_repeat","flip_cut","flip_unknown","flip_missed","flip_uneven","over_budget","degrade","ring_miss","bypass","source_late","blade_capable", "blade_active", "blade_enabled", "blade_applied", "blade_path_reason", "blade_frames", "blade_presented_frames", "blade_phase", "blade_with_focus", "sr_capable", "sr_selected", "sr_cascade_active", "sr_cascade_frames", "sr_inverse_active", "sr_inverse_frames", "sr_history_frames", "sr_gpu_limited", "sr_cache_builds", "sr_width", "sr_height", "sr_output_width", "sr_output_height",
                "sr_managed_app", "sr_virtual_width", "sr_virtual_height", "engine", "fresh", "state", "multiplier", "cap_fps", "base_fps", "auto", "auto_floor",
                "focus_status", "focus_frames", "post", "post_active", "post_error", "gpu_us_avg", "gpu_post_us_avg", "gpu_analysis_us_avg", "analysis_pairs", "last_problem",
                "steam_ui", "width", "height", "message", "trace", "transfer", "hdr_enabled", "post_hdr_limited")
        keys += ("direct_online","direct_packets","direct_checked","direct_matched","vector_between",
                 "direct_signal","input_source","input_retimed","pulse_joint_uses","flip_ontime","time_ns")
        return {k: st.get(k) for k in keys if k in st}

    def _end_session(self, reason: str) -> None:
        summary = self.stats.finish()
        if summary and self.cur[0] == self.app:
            self.book.end_session(*self.cur, summary, self.sr_mode)
        self.light_dropped = False
        if summary and self.telemetry is not None:
            self.telemetry.session({"app": self.app, "reason": reason, "end": round(time.time()), **summary})
        if summary and self.journal:
            self.journal("service", "session-summary", app=self.app, **summary)

    def stop(self) -> None:
        with self._lifecycle_lock:
            if getattr(self, "_stop_complete", False):
                return
            self._stopped = True
            self._stop()
            self._stop_complete = True

    def _stop(self) -> None:
        """Plugin unload: TDP back to the player's, HDR output back on, HUD hidden, generation left
        as the engine runs it."""
        actions = [self.resolution.stop, lambda: self.benchmark.abort("Plugin stopped"), lambda: self._end_session("unload")]
        if self.optimizer: actions.append(self.optimizer.stop)
        if self.boost is not None:
            actions.append(self.boost.stop)
        actions.extend([lambda: self._hdr_output(True, True, self.clock()),
                        lambda: self.governor.stop("unload")])
        if self.split is not None:
            actions.append(self.split.stop)
        if self.gclock is not None:
            actions.append(self.gclock.stop)
        if self.hud is not None:
            actions.append(lambda: self.hud.tick(False, None))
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
