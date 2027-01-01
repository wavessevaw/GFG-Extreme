"""Eclipse persists the generation policy. Legacy settings are read only for migration."""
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
    # Test 1 allowed these features to be disabled. Never preserve a
    # hidden off switch when upgrading to the automatic controller.
    return {"mode": mode if mode in MODES or mode == "off" else "autopilot", "hud": True}

class Settings:
    def __init__(self, path, owner=None):
        self.path, self.owner = Path(path), owner
        # First enable explicitly targets the game currently open in Steam.
        # Preserve the on/off choice on every upgrade.
        self.data = normalize(read_json(self.path, {"mode": "off"}))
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
