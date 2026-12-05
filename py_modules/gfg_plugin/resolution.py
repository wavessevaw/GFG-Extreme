"""Arm the fixed 640p compositor path while Steam owns the per-game resolution."""


class ResolutionController:
    def __init__(self, settings, ctl, clock):
        self.settings, self.ctl, self.clock = settings, ctl, clock
        self.app = self.token = self.sent = self.pending_until = 0
        self.height = 640
        self.message = "Off"

    def enabled(self, app=0):
        return self.settings.core_for(app)["super_resolution"]

    def start(self, app, launch):
        self.ctl.set_var("kfg_sr", f"{app}:640:0")
        self.app = app
        self.sent = self.clock()
        self.pending_until = self.sent + 30 if launch else 0
        self.message = "Waiting for Steam 640p surface" if launch else "Observing current surface"

    def launch(self, app):
        if type(app) is not int or not 1 < app <= 0xffffffff or app == 769 or not self.enabled(app):
            return False
        st = self.ctl.status() or {}
        if not st.get("fresh") or not st.get("sr_capable") or not st.get("sr_single_capable") or (st.get("sr_output_width"), st.get("sr_output_height")) != (1280, 800):
            return False
        if self.app == app and (self.pending_until > self.clock() or app == st.get("app_id")):
            return False
        self.start(app, True)
        return True

    def stop(self):
        if self.app:
            self.ctl.set_var("kfg_sr", "0")
        self.app = self.token = self.pending_until = 0
        self.message = "Waiting for launch" if self.enabled() else "Off"

    def tick(self, game, st):
        target = self.app if self.pending_until > self.clock() else game
        if not self.enabled(target):
            # A backend/Decky restart may leave a compositor request alive.
            # Do not rely solely on the controller's in-memory app field.
            if not self.app and st.get("fresh") and st.get("sr_capable") and (st.get("sr_managed_app") or st.get("sr_selected") or st.get("sr_model_active") in ("sep6", "light", "ultra")):
                self.ctl.set_var("kfg_sr", "0")
            self.stop()
            return
        if not st.get("fresh") or not st.get("sr_capable"):
            self.message = "Waiting for compatible Gamescope"
            return
        if not st.get("sr_single_capable"):
            # Never arm an older runtime whose SR is a different algorithm.
            if not self.app and (st.get("sr_managed_app") or st.get("sr_selected") or st.get("sr_active")):
                self.ctl.set_var("kfg_sr", "0")
            self.stop()
            self.message = "Reinstall Gamescope and reboot"
            return
        if (st.get("sr_output_width"), st.get("sr_output_height")) != (1280, 800):
            self.stop()
            self.message = "Requires a 1280 × 800 output"
            return
        now = self.clock()
        if st.get("app_id") == self.app:
            self.pending_until = 0
        if self.pending_until > now:
            game = self.app
        if not game:
            self.stop()
        elif self.app != game:
            self.start(game, False)
        elif now - self.sent >= 6:
            self.ctl.set_var("kfg_sr", f"{self.app}:{self.height}:{self.token}")
            self.sent = now

    def observe(self, st, live, sensors, target, budget=None, external=None):
        if not self.app or st.get("app_id") != self.app or st.get("steam_ui") or not st.get("fresh"):
            return
        actual = (st.get("sr_width"), st.get("sr_height"))
        if st.get("sr_selected") and actual == (1024, 640):
            if "sr_model_active" in st:
                mode = st.get("sr_model_active")
                self.message = "640p confirmed; Super Resolution active" if mode == "sep6" and st.get("sr_active") else "640p confirmed; waiting for selected model"
            else:
                self.message = "640p confirmed; Native SR active"
        elif st.get("sr_selected"):
            self.message = "Reconstructing existing surface; Steam 640p not confirmed"
        else:
            self.message = "Steam 640p not confirmed or surface unsupported"
