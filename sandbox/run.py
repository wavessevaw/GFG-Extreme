"""Sandbox scenarios: the real GFG Extreme service on the virtual Deck.

    python3 -m sandbox.run                 # all scenarios, summary table
    python3 -m sandbox.run --only battery  # some
    python3 -m sandbox.run --report docs/SANDBOX_REPORT.md --json build/sandbox.json

Each scenario plays N seconds at one tick per second and checks what the controllers did:
which point the pilot locked, what the Governor did with the TDP, whether the game held the
point, whether the engine confirmed every policy, and that nothing fought anything.
Model results, not hardware measurements.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "py_modules"))

from gfg_plugin import settings as settings_mod  # noqa: E402
from gfg_plugin.service import Service  # noqa: E402
from gfg_plugin.game_book import GameBook  # noqa: E402
from gfg_plugin.pilot import ladder  # noqa: E402


from .vdeck import VClock, VControl, VEngine, VGame, VModel, VPower, VSensors  # noqa: E402


class MemSettings(settings_mod.Settings):
    def __init__(self, data: Dict[str, Any]) -> None:
        self.path = Path("/nonexistent")
        self.owner = None
        self.exists = True
        self.data = settings_mod.normalize(data)

    def _commit(self, data) -> None:
        self.data = data
        self.rev = getattr(self, "rev", 0) + 1


@dataclass
class Rig:
    clock: VClock
    game: VGame
    power: VPower
    engine: VEngine
    sensors: VSensors
    service: Service
    settings: MemSettings
    log: List[Dict[str, Any]] = field(default_factory=list)
    timeline: List[Dict[str, Any]] = field(default_factory=list)


def make_rig(game: VGame, *, fg: str = "auto", objective: str = "balanced", preference: str = "auto",
             refresh: int = 90, user_tdp: float = 15.0, ambient: float = 25.0, battery: float = 80.0,
             external_power: bool = False, base_fps: int = 45, power_enabled: bool = True,
             split: bool = True, gpu_clock: bool = True, dock: bool = False, game_list: bool = False,
             above_x3: bool = False, boost: bool = False) -> Rig:
    clock = VClock()
    power = VPower(user_tdp=user_tdp, maximum=max(15.0, user_tdp))
    engine = VEngine(clock, game, power, refresh=refresh)
    sensors = VSensors(clock, power, ambient=ambient)
    sensors.battery, sensors.external_power = battery, external_power
    sensors.engine = engine
    data = settings_mod.defaults()
    data["profiles"]["default"].update({"fg": fg, "objective": objective, "base_fps": base_fps})
    data["autopilot"]["preference"] = preference
    data["power"]["enabled"] = power_enabled
    data["hud"]["enabled"] = False
    data["engine"]["above_x3"] = above_x3
    st = MemSettings(data)
    log: List[Dict[str, Any]] = []
    # The real game list only where a scenario asks for it: VGame's default app id is a listed
    # heavy game, and every other scenario measures its game from scratch.
    engine.dock = dock
    book = GameBook(None) if game_list else GameBook(None, list_path=Path("/nonexistent"))
    svc = Service(settings=st, ctl=VControl(engine), book=book, display=lambda: engine.dock, actuator=power, model=VModel(), sensors=sensors,
                  battery=sensors.read_battery, hud=None, hud_path="/dev/shm/gfg-extreme-hud.raw", clock=clock,
                  journal=lambda src, kind, **f: log.append({"t": clock(), "src": src, "kind": kind, **f}))
    return Rig(clock, game, power, engine, sensors, svc, st, log)


def play(rig: Rig, seconds: int, events: Optional[Dict[int, Callable[[Rig], None]]] = None) -> None:
    events = events or {}
    start = len(rig.timeline)
    for i in range(seconds):
        k = start + i
        if k in events:
            events[k](rig)
        rig.engine.step()
        rig.sensors.step()
        snap = rig.service.tick()
        rig.timeline.append({
            "t": k, "point": snap["pilot"]["point"], "phase": snap["pilot"]["phase"], "cap": rig.engine.cap,
            "rate": round(rig.engine.rate, 2), "capability": round(rig.engine.capability, 2),
            "tdp": rig.power.tdp, "draw": rig.power.draw, "temp": rig.sensors.temp, "battery": rig.sensors.battery,
            "objective": snap["objective"], "policy": snap["policy"]["state"], "game": snap["game"],
            "sends": rig.engine.sends, "gov_paused": bool(snap["governor"].get("paused")),
            "mult": rig.engine._int("kfg_multiplier"), "base": rig.engine._int("kfg_base_fps"),
            "cpu_share": round(rig.engine.cpu_share, 2), "gpu_share": round(getattr(rig.engine, "gpu_share", 1.0), 3), "split_phase": (snap.get("split") or {}).get("phase"),
        })
        rig.clock.t += 1.0


def metrics(rig: Rig, skip: int = 60, until: Optional[int] = None) -> Dict[str, Any]:
    rows = [r for r in rig.timeline[skip:until] if r["game"]]
    if not rows:
        return {}
    held = [r for r in rows if r["cap"] and r["rate"] >= 0.95 * r["cap"]]
    locked = [r for r in rows if r["phase"] in ("locked", "fixed")]
    return {
        "seconds": len(rows),
        "smooth_pct": round(100.0 * len(held) / len(rows), 1),
        "point_final": rows[-1]["point"],
        "points": sorted({r["point"] for r in locked}),
        "tdp_final": rows[-1]["tdp"],
        "tdp_avg": round(statistics.fmean(r["tdp"] for r in rows), 2),
        "draw_avg_w": round(statistics.fmean(r["draw"] for r in rows), 2),
        "energy_wh": round(sum(r["draw"] for r in rows) / 3600.0, 3),
        "temp_max": round(max(r["temp"] for r in rows), 1),
        "confirmed_pct": round(100.0 * sum(r["policy"] == "confirmed" for r in rows) / len(rows), 1),
        "conflict_s": sum(r["policy"] == "conflict" for r in rows),
        "sends": rows[-1]["sends"] - rows[0]["sends"],
        "objective_final": rows[-1]["objective"],
        "demotions": rig.service.pilot.demotions,
        "promotions": rig.service.pilot.promotions,
        "tdp_writes": rig.power.writes,
    }


