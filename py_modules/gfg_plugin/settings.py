"""GFG Extreme 3.0 settings: one JSON file, validated on every load and change.

Profiles: "default" applies to every game without its own profile; "app:<Steam app id>" is a
game's own profile, made when the player chooses "only this game" for the running game.
A profile holds what the player picks per game: frame generation, the power objective and
the filters. HUD and Autopilot preference are global.
"""
from __future__ import annotations

import copy
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Tuple

from . import filters
from .user_files import read_json, write_json_atomic

SCHEMA = 3
FG_MODES = ("off", "auto", "x2", "x3", "x3.75", "custom")
TELEMETRY_LEVELS = ("minimal", "standard", "debug")
OBJECTIVES = ("autopilot", "battery", "balanced", "quality")
AUTOPILOT_PREFERENCES = ("auto", "battery", "smoothness")
HUD_POSITIONS = ("top-left", "top-right", "bottom-left", "bottom-right")
HUD_DETAILS = ("minimal", "standard")
BASE_FPS_RANGE = (20, 90)
DEFAULT_PROFILE = "default"
CORE_FIELDS = ("super_resolution", "sr_focus", "blade", "sr_light")


def default_profile() -> Dict[str, Any]:
    return {"name": "Default", "fg": "auto", "base_fps": 45, "objective": "autopilot",
            "filters": dict(filters.OFF)}


def defaults() -> Dict[str, Any]:
    return {
        "schema": SCHEMA,
        "profiles": {DEFAULT_PROFILE: default_profile()},
        "hud": {"enabled": True, "position": "top-right", "detail": "standard"},
        "autopilot": {"preference": "auto"},
        "power": {"optimizer": True, "enabled": True, "split": True, "gpu_clock": True},
        "engine": {"blade": False, "sr_light": False, "super_resolution": False, "sr_focus": True, "hdr": True, "hdr_output": True, "above_x3": False, "boost": False, "boost_mult": 1.5},
        "telemetry": {"level": "standard"},
        "migrated_from": None,
    }


def profile_key(app_id: Any) -> Optional[str]:
    try:
        app = int(app_id)
    except (TypeError, ValueError, OverflowError):
        return None
    return f"app:{app}" if app > 0 and app != 769 else None


def _int_in(value: Any, low: int, high: int, default: int) -> int:
    try:
        v = int(value)
    except (TypeError, ValueError, OverflowError):
        return default
    return min(high, max(low, v))


def normalize_profile(raw: Any, name: str = "Default") -> Dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}
    base = default_profile()
    overrides = raw.get("core")
    core = {k: overrides[k] for k in CORE_FIELDS if type(overrides.get(k)) is bool} if isinstance(overrides, dict) else {}
    return {
        **({"core": core} if core else {}),
        "name": str(raw.get("name") or name)[:80],
        # Dash offers only Off; every other stored choice now means the mode picks the multiplier.
        "fg": "off" if raw.get("fg") == "off" else "auto",
        "base_fps": _int_in(raw.get("base_fps"), *BASE_FPS_RANGE, base["base_fps"]),
        "objective": raw.get("objective") if raw.get("objective") in OBJECTIVES else base["objective"],
        "filters": filters.normalize(raw.get("filters")),
    }


def normalize(raw: Any) -> Dict[str, Any]:
    raw = raw if isinstance(raw, dict) else {}
    out = defaults()
    profiles = raw.get("profiles") if isinstance(raw.get("profiles"), dict) else {}
    for key, value in profiles.items():
        if key == DEFAULT_PROFILE or (isinstance(key, str) and key.startswith("app:") and key[4:].isdigit()):
            out["profiles"][key] = normalize_profile(value, "Default" if key == DEFAULT_PROFILE else key)
    hud = raw.get("hud") if isinstance(raw.get("hud"), dict) else {}
    out["hud"] = {
        "enabled": bool(hud.get("enabled", True)),
        "position": hud.get("position") if hud.get("position") in HUD_POSITIONS else "top-right",
        "detail": hud.get("detail") if hud.get("detail") in HUD_DETAILS else "standard",
    }
    ap = raw.get("autopilot") if isinstance(raw.get("autopilot"), dict) else {}
    out["autopilot"] = {"preference": ap.get("preference") if ap.get("preference") in AUTOPILOT_PREFERENCES else "auto"}
    power = raw.get("power") if isinstance(raw.get("power"), dict) else {}
    out["power"] = {"optimizer": bool(power.get("optimizer", True)), "enabled": bool(power.get("enabled", True)), "split": bool(power.get("split", True)),
                    "gpu_clock": bool(power.get("gpu_clock", True))}
    eng = raw.get("engine") if isinstance(raw.get("engine"), dict) else {}
    out["sr_profiles"] = copy.deepcopy(raw["sr_profiles"]) if isinstance(raw.get("sr_profiles"), dict) else {}
    out["engine"] = {"blade": eng.get("blade") is True, "sr_light": eng.get("sr_light") is True, "super_resolution": eng.get("super_resolution") is True, "sr_focus": eng.get("sr_focus") is not False, "hdr": bool(eng.get("hdr", True)), "hdr_output": bool(eng.get("hdr_output", True)),
                     # Above x3 (user, 3.1.1): x3.75 plays badly, so it is unlocked only here.
                     "above_x3": bool(eng.get("above_x3", False)),
                     # Boost (user, 3.1.1): a camera turn of ~1 s gets x1.25-x1.75 until the stick rests.
                     "boost": bool(eng.get("boost", False)),
                     "boost_mult": eng.get("boost_mult") if eng.get("boost_mult") in (1.25, 1.5, 1.75) else 1.5}
    tel = raw.get("telemetry") if isinstance(raw.get("telemetry"), dict) else {}
    out["telemetry"] = {"level": tel.get("level") if tel.get("level") in TELEMETRY_LEVELS else "standard"}
    out["benchmarks"] = copy.deepcopy(raw.get("benchmarks", {})) if isinstance(raw.get("benchmarks"), dict) else {}
    out["migrated_from"] = raw.get("migrated_from") if isinstance(raw.get("migrated_from"), (str, type(None))) else None
    return out


class Settings:
    def __init__(self, path: Path, owner: Optional[Tuple[int, int]] = None,
                 clock: Callable[[], float] = time.time) -> None:
        self.path = Path(path)
        self.owner = owner
        self.clock = clock
        self.exists = self.path.exists()
        self.data = normalize(read_json(self.path, {}))

    def _commit(self, data):
        write_json_atomic(self.path, data, self.owner)
        self.data = data
        self.rev = getattr(self, "rev", 0) + 1
        self.exists = True

    def save(self) -> None:
        self._commit(self.data)

    def replace(self, data: Dict[str, Any]) -> None:
        self._commit(normalize(data))

    def _set_profiles(self, profiles):
        self._commit({**self.data, "profiles": profiles})

    # ---------------------------------------------------------------- profiles
    def profile_for(self, app_id: Any) -> Tuple[str, Dict[str, Any]]:
        key = profile_key(app_id)
        if key and key in self.data["profiles"]:
            return key, copy.deepcopy(self.data["profiles"][key])
        return DEFAULT_PROFILE, copy.deepcopy(self.data["profiles"][DEFAULT_PROFILE])

    def core_for(self, app_id):
        profile = self.data["profiles"].get(profile_key(app_id), {})
        return {key: profile.get("core", {}).get(key, self.data["engine"][key]) for key in CORE_FIELDS}

    def set_core(self, key, technology, enabled):
        if type(enabled) is not bool or technology not in ("super_resolution", "sr_light", "sr_ultra", "focus", "blade"):
            raise ValueError("Invalid technology selection")
        profiles = self.data["profiles"]
        if key not in profiles:
            raise ValueError("Profile is no longer available")
        profile = profiles[key]
        selected = self.data["engine"] if key == DEFAULT_PROFILE else self.core_for(key[4:])
        if technology == "focus" and not selected["super_resolution"]:
            return self.update_profile(key, {"filters": {**profile["filters"], "focus": enabled}})
        if technology in ("sr_light", "sr_ultra"):
            light = technology == "sr_light"
            if not enabled and (not selected["super_resolution"] or selected["sr_light"] != light):
                return copy.deepcopy(selected)  # stale/off click cannot disable the other model
            changes = {"super_resolution": enabled, "sr_light": light}
            if enabled and not selected["super_resolution"]:
                changes["sr_focus"] = True
        else:
            field = "sr_focus" if technology == "focus" else technology
            changes = {field: enabled}
            if field == "super_resolution" and enabled and not selected[field]:
                changes["sr_focus"] = True
        if key == DEFAULT_PROFILE:
            return self.set_section("engine", changes)
        return self.update_profile(key, {"core": {**profile.get("core", {}), **changes}})

    def update_profile(self, key: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        if key not in self.data["profiles"]:
            raise KeyError(key)
        merged = {**self.data["profiles"][key], **changes}
        profile = normalize_profile(merged, self.data["profiles"][key]["name"])
        self._set_profiles({**self.data["profiles"], key: profile})
        return copy.deepcopy(self.data["profiles"][key])

    def make_game_profile(self, app_id: Any, name: str = "") -> str:
        key = profile_key(app_id)
        if key is None:
            raise ValueError("no game is running")
        if key not in self.data["profiles"]:
            base = copy.deepcopy(self.data["profiles"][DEFAULT_PROFILE])
            base["name"] = name or key
            self._set_profiles({**self.data["profiles"], key: normalize_profile(base, base["name"])})
        return key

    def save_benchmark(self, key: str, app_id: Any, record: Dict[str, Any]) -> None:
        """Commit the accepted measurement and profile together, or neither."""
        profile = profile_key(app_id)
        if profile is None:
            raise ValueError("no game is running")
        candidate = copy.deepcopy(self.data)
        if profile not in candidate["profiles"]:
            candidate["profiles"][profile] = normalize_profile(
                {**candidate["profiles"][DEFAULT_PROFILE], "name": profile}, profile)
        candidate.setdefault("benchmarks", {})[key] = copy.deepcopy(record)
        self._commit(candidate)

    def drop_game_profile(self, app_id: Any) -> bool:
        key = profile_key(app_id)
        if key in self.data["profiles"]:
            self._set_profiles({k: p for k, p in self.data["profiles"].items() if k != key})
            return True
        return False

    # ---------------------------------------------------------------- globals
    def set_section(self, section: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        if section not in ("hud", "autopilot", "power", "telemetry", "engine"):
            raise KeyError(section)
        candidate = copy.deepcopy(self.data)
        candidate[section] = {**candidate[section], **changes}
        # Explicit OFF at the Default (all games) scope must stop every SR
        # override, including old per-app ON preferences. Leave Focus/Blade intact.
        if section == "engine" and changes.get("super_resolution") is False:
            for key, profile in candidate["profiles"].items():
                if key != DEFAULT_PROFILE and profile.get("core", {}).get("super_resolution") is True:
                    profile["core"]["super_resolution"] = False
        # Every new SR activation starts with Focus on. An explicit override
        # during this activation is independent of the standalone profile.
        if section == "engine" and changes.get("super_resolution") is True and not self.data["engine"]["super_resolution"]:
            candidate["engine"]["sr_focus"] = True
        self.replace(candidate)
        return copy.deepcopy(self.data[section])
