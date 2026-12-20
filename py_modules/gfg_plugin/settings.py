"""Lite persists one global mode. Legacy settings are read only for migration."""
from pathlib import Path
from .user_files import read_json, write_json_atomic

MODES = ("quality", "balanced", "battery", "autopilot")
def normalize(raw):
    raw = raw if isinstance(raw, dict) else {}
    if "mode" in raw:
        mode = raw["mode"]
    else:
        profiles = raw.get("profiles")
        p = profiles.get("default", {}) if isinstance(profiles, dict) else {}
        p = p if isinstance(p, dict) else {}
        power = raw.get("power")
        mode = "off" if p.get("fg") == "off" or (isinstance(power, dict) and power.get("enabled") is False) else p.get("objective", "autopilot")
    legacy_hud = raw.get("hud")
    hud = legacy_hud if isinstance(legacy_hud, bool) else bool(legacy_hud.get("enabled", True)) if isinstance(legacy_hud, dict) else True
    data = {"mode": mode if mode in MODES or mode == "off" else "autopilot", "hud": hud}
    if raw.get("input_assist") is False:
        data["input_assist"] = False
    return data

class Settings:
    def __init__(self, path, owner=None):
        self.path, self.owner = Path(path), owner
        self.data = normalize(read_json(self.path, {}))
        self.rev = 0

    def save(self):
        write_json_atomic(self.path, self.data, self.owner)

    def set_mode(self, mode):
        if mode not in MODES and mode != "off":
            raise ValueError("Invalid generation mode")
        candidate = {**self.data, "mode": mode}
        write_json_atomic(self.path, candidate, self.owner)
        self.data = candidate
        self.rev += 1
        return mode

    def set_input_assist(self, enabled):
        if not isinstance(enabled, bool):
            raise ValueError("Invalid input assist state")
        candidate = normalize({**self.data, "input_assist": enabled})
        write_json_atomic(self.path, candidate, self.owner)
        self.data = candidate

    def set_hud(self, enabled):
        if not isinstance(enabled, bool):
            raise ValueError("Invalid HUD state")
        candidate = {**self.data, "hud": enabled}
        write_json_atomic(self.path, candidate, self.owner)
        self.data = candidate
        return enabled
