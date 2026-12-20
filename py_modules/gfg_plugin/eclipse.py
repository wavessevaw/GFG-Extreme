# SPDX-License-Identifier: GPL-3.0-or-later
"""One acknowledged presentation policy. No power actuator or sensor loop."""
import subprocess
import time
from .policy import Policy, PolicyCoordinator
from .rates import Rates, live_for

OFF = Policy(0, 0, 0)
HALF_REFRESH = Policy(2, 0, 0)


def valid(st):
    if not (st.get("fresh") and st.get("lite_capable") and st.get("predictive_version") == 6):
        return False
    for key in ("time_ns", "policy", "req_multiplier", "req_base_fps", "req_auto_floor",
                "app_id", "refresh_ns"):
        if type(st.get(key)) is not int or not 0 <= st[key] <= 0xffffffffffffffff:
            return False
    return st["app_id"] <= 0xffffffff and (st["refresh_ns"] == 0 or 1000000 <= st["refresh_ns"] <= 1000000000)


class Eclipse:
    def __init__(self, settings, ctl, journal=None, clock=time.monotonic):
        self.settings, self.ctl, self.clock = settings, ctl, clock
        self.coord = PolicyCoordinator(ctl, clock=clock, journal=journal)
        self.rates = Rates()
        self.app, self.seen = 0, 0.
        self.assist_pending, self.assist_retry = None, 0.
        self.engaged = False
        self.last_live = None

    def _sync_assist(self, st, now):
        actual = st.get("input_assist")
        wanted = self.settings.data.get("input_assist", True)
        if st.get("predictive_version") != 6 or not isinstance(actual, bool):
            return
        if actual == wanted:
            self.assist_pending = None
        elif self.assist_pending != wanted or now >= self.assist_retry:
            self.assist_pending, self.assist_retry = wanted, now + 5.
            try:
                self.ctl.input_assist(wanted)
            except (OSError, RuntimeError, TimeoutError, subprocess.SubprocessError):
                self.assist_retry = now + 15.

    def tick(self):
        now = self.clock()
        error = self.ctl.control_guard()
        if error or not self.ctl.controller_lease.active():
            self.rates = Rates()
            self.last_live = None
            return {"game": False, "controller": error or "Another controller owns Gamescope"}
        st = self.ctl.status()
        if not valid(st):
            self.rates = Rates()
            self.last_live = None
            return {"game": False, "controller": "Waiting for Eclipse engine"}
        app = st["app_id"]
        if app and app != 769:
            self.seen = now
        elif now - self.seen <= 10:
            app = self.app
        else:
            app = 0
        if self.app != app:
            self.app, self.rates, self.last_live = app, Rates(), None
        self._sync_assist(st, now)
        active = self.settings.data["mode"] != "off" and bool(app)
        wanted = HALF_REFRESH if active else OFF
        self.coord.want(wanted)
        self.engaged |= active
        status = self.coord.tick(st)
        if not active and status["state"] == "confirmed":
            self.engaged = False
        hz = round(1e9 / st["refresh_ns"]) if st["refresh_ns"] else None
        engine = self._engine_view(st)
        live = live_for(st, self.rates.update(st))
        # The panel opens over Steam. Show the previous in-game sample
        # only briefly, labeled as such. Never treat a QAM paint as FPS.
        if st.get("steam_ui"):
            self.rates = Rates()
            if self.last_live and 0 <= now-self.last_live[0] <= 5:
                live = dict(self.last_live[1], paused=True)
                # The device closes on the Steam overlay. Keep only the
                # labeled sample, never the stick values or a stale toggle.
                if engine.get("input_assist") and self.last_live[2].get("input_assist"):
                    for key in ("input_confidence", "input_source"):
                        engine[key] = self.last_live[2].get(key)
        elif live["fps"] is not None:
            self.last_live = now, live, engine
        return {"app":app, "game":bool(app), "refresh":hz, "live":live,
                "engine":engine, "policy":status, "eclipse":True}

    def stop(self):
        if not self.engaged:
            return
        if not self.ctl.control_guard() and self.ctl.controller_lease.active():
            st = self.ctl.status()
            if valid(st):
                self.ctl.set_var("kfg_multiplier", 0)
                self.ctl.set_var("kfg_base_fps", 0)
                self.engaged = False
                # A quick off/on must supersede an in-flight acknowledgement.
                self.coord.pending = None
                self.coord.s.applied = None
                self.coord.want(OFF)
                self.last_live = None

    @staticmethod
    def _engine_view(st):
        keys = ("lite_capable", "state", "fresh", "steam_ui", "output_height", "transfer",
                "multiplier", "cap_fps", "predictive", "predictive_version", "input_assist",
                "input_source", "input_confidence", "input_pairs", "input_braked", "input_retimed",
                "gpu_us_avg", "predict_delay_slots", "predict_cooldown", "predict_pressure",
                "predict_bridge", "predict_project", "predict_settle", "predict_late", "predict_duplicate",
                "predict_cut", "predict_quiet", "flip_real", "flip_gen", "flip_repeat",
                "flip_unknown", "flip_missed", "flip_uneven")
        return {key: st[key] for key in keys if key in st}
