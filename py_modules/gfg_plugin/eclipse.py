# SPDX-License-Identifier: GPL-3.0-or-later
"""One acknowledged presentation policy. No power actuator or sensor loop."""
import time
from .kedavra import compatible_status
from .policy import Policy, PolicyCoordinator
from .rates import Rates, live_for, VECTOR_COUNTERS, valid_counter

OFF = Policy(0, 0, 0)
HALF_REFRESH = Policy(2, 0, 0)


def valid(st):
    if not st.get("fresh") or not compatible_status(st):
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
        self.app, self.seen, self.refresh = 0, 0., 0
        self.engaged = False
        self.last_live = None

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
        if self.app != app or self.refresh != st["refresh_ns"]:
            self.refresh = st["refresh_ns"]
            self.app, self.rates, self.last_live = app, Rates(), None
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
                # The menu interrupts both stick sampling and turn tracking.
                # Preserve the last labels, but leave session totals current.
                for key in ("input_source", "motion_lock", "cap_fps"):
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
                "multiplier", "cap_fps", "predictive", "predictive_version", "pulse_turns",
                "input_source", "input_confidence", "input_pairs",
                "gpu_us_avg", "predict_delay_slots", "predict_cooldown", "predict_pressure",
                "predict_bridge", "predict_project", "predict_settle", "predict_late", "predict_duplicate",
                "predict_cut", "predict_quiet", "flip_real", "flip_gen", "flip_repeat",
                "flip_unknown", "flip_missed", "flip_uneven", "flip_ontime", "flip_ns",
                "predict_queued_bridge", "shutter_pause", "predict_current_pair")
        view = {key: st[key] for key in keys if key in st}
        # Optional diagnostics never gate the controller. A requested camera
        # lead is neither a verified GPU correction nor a presented frame.
        for key in ("input_braked", "input_retimed", "motion_locks", "projection_checks",
                    "projection_misses", "pulse_lead_samples", "motion_safety",
                    "beat_gaps", "beat_repaints", "beat_late_skips",
                    "continuum_slots", "continuum_edges", "continuum_budget_skips",
                    "pulse_joint_pairs", "pulse_joint_uses", "vector_mlp") + VECTOR_COUNTERS:
            value = st.get(key)
            if valid_counter(value):
                view[key] = value
        lock = st.get("motion_lock")
        if type(lock) is int and 0 <= lock <= 4:
            view["motion_lock"] = lock
        return view
