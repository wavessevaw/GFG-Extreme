"""GFG Extreme 3.0: the Decky backend.

Runs as root (plugin.json "root" flag): it installs the KEDAVRA Gamescope and writes the TDP.
Files in the user's home are handed to the user; session-bus tools run as the user.
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, Optional

import decky  # provided by Decky Loader at runtime

from . import engine_gate, paths
from .activity_log import ActivityLog
from .coexist import Coexistence
from .game_model import GameModelStore
from .game_book import GameBook
from .governor_battery import read_battery
from .governor_power import SteamDeckPowerActuator
from .host_sensors import HostSensors, device_name
from .kedavra.ctl import Control
from .kedavra.controller import ControllerLease
from .kedavra.hud import Hud
from .kedavra.install import Installer
from .service import Service
from .settings import Settings, profile_key
from .steamos_tdp import SteamOSManagerTdp
from .user_files import ensure_dir, home_owner, read_json, write_json_atomic

PLUGIN_DIR = Path(__file__).resolve().parent.parent.parent


class Plugin:
    async def _main(self) -> None:
        self.home = Path(decky.DECKY_USER_HOME)
        self.owner = home_owner(self.home)
        uid = self.owner[0] if self.owner else 1000
        self.data = paths.data_dir(self.home)
        self.runtime = paths.runtime_dir(self.home)
        ensure_dir(self.runtime, self.owner, stop=self.home)
        self.log = ActivityLog(self.runtime / "activity.jsonl", owner=self.owner)
        self.settings = Settings(self.data / "settings.json", self.owner)
        if not self.settings.exists: await self._worker(self.settings.save)
        self.ctl = Control(self.home, PLUGIN_DIR, uid=uid, data=self.runtime)
        self.controller_lease = ControllerLease("gfg")
        self.ctl.controller_lease = self.controller_lease
        self.inst = Installer(PLUGIN_DIR, self.home, uid=uid)
        self.coexist = Coexistence(self.home, owner=self.owner, version=paths.VERSION)
        self.ctl.control_guard = self.coexist.control_error
        manager = SteamOSManagerTdp(home=str(self.home))
        actuator = SteamDeckPowerActuator(manager=manager, marker=self.home / ".config/gfg-extreme/runtime/tdp-cap.json")
        actuator.journal = lambda kind, **f: self.log.record("power", kind, **f)
        ensure_dir(self.home / ".config/gfg-extreme/runtime", self.owner, stop=self.home)
        model = GameModelStore(self.data / "game-models.json", owner=self.owner)
        self.service=Service(settings=self.settings,ctl=self.ctl,actuator=actuator,model=model,
            sensors=HostSensors(),battery=read_battery,book=GameBook(self.data / "game-book.json", save=lambda path, value: write_json_atomic(path, value, self.owner)),hud=Hud(paths.HUD_PATH),hud_path=str(paths.HUD_PATH),
            journal=lambda src,kind,**f:self.log.record(src,kind,**f))
        self.lock = asyncio.Lock()
        self._installer_lock = asyncio.Lock()
        self._gate_at, self._gate_cache = -1e9, {}
        self._host_at, self._host_cache = -1e9, {}
        self.state: Dict[str, Any] = {}
        self.stopping = False
        loop = asyncio.get_event_loop()
        self.tasks = [loop.create_task(self._loop()), loop.create_task(self._health())]
        self.log.record("plugin", "start", version=paths.VERSION)

    async def _worker(self, fn, *args, **kwargs):
        """Cancellation must not release our lock while its thread can still write."""
        worker = asyncio.create_task(asyncio.to_thread(fn, *args, **kwargs))
        cancelled = False
        while not worker.done():
            try:
                await asyncio.shield(worker)
            except asyncio.CancelledError:
                cancelled = True
            except Exception:
                break
        if cancelled:
            # Retrieve an exception too, so the worker never becomes unobserved.
            if not worker.cancelled():
                worker.exception()
            raise asyncio.CancelledError
        return worker.result()

    async def _loop(self) -> None:
        while not self.stopping:
            started = time.monotonic()
            try:
                async with self.lock:
                    if self.stopping:
                        return
                    if (await self._worker(self._gate)).get("state") == "ready":
                        self.state = await self._worker(self.service.tick)
                    else:
                        await self._worker(self.service.governor.stop, "runtime-not-ready")
                        self.state = {}
            except Exception as error:
                decky.logger.warning(f"tick: {error}")
            await asyncio.sleep(max(0.2, 1.0 - (time.monotonic() - started)))

    async def _installer_worker(self, fn, *args, **kwargs):
        # Installation and boot confirmation mutate the same mount/rollback
        # records. Serialize them separately from the realtime control tick.
        if not hasattr(self, "_installer_lock"):
            self._installer_lock = asyncio.Lock()
        async with self._installer_lock:
            return await self._worker(fn, *args, **kwargs)

    async def _health(self) -> None:
        # A boot that mounted KEDAVRA is confirmed only once its Gamescope writes status; an
        # unconfirmed boot is rolled back on the next boot.
        while not self.stopping:
            try:
                await self._installer_worker(self.inst.mark_healthy)
            except Exception as error:
                decky.logger.warning(f"health: {error}")
            await asyncio.sleep(5)

    async def _unload(self) -> None:
        self.stopping = True
        if getattr(self, "_shutdown_task", None) is None or (self._shutdown_task.done() and not self._shutdown_task.cancelled() and self._shutdown_task.exception() is not None):
            self._shutdown_task = asyncio.create_task(self._shutdown())
        # Keep one shutdown running even if the host cancels an unload caller.
        await asyncio.shield(self._shutdown_task)

    async def _shutdown(self) -> None:
        tasks = getattr(self, "tasks", [])
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        async with self.lock:
            await self._worker(self.service.stop)
        if hasattr(self, "controller_lease"):
            await self._worker(self.controller_lease.release)
        self.log.record("plugin", "unload")

    async def _uninstall(self) -> None:
        # Drain workers and restore power before releasing shared engine ownership.
        await self._unload()

    # ------------------------------------------------------------------ state
    def _gate(self) -> Dict[str, Any]:
        """First-run gate, re-checked at most every 5 s (findmnt is a subprocess)."""
        now = time.monotonic()
        if now - self._gate_at < 5.0 and self._gate_cache:
            return self._gate_cache
        self._gate_at = now
        self._gate_cache = engine_gate.gate(self.inst.installed_version(), self.inst.bundled_version(),
                                            self.inst._mounted(), engine_gate.boot_id(),
                                            engine_gate.read_record(self.data / "engine-install.json"))
        return self._gate_cache

    def _host(self) -> Dict[str, Any]:
        """Device name and the other plugins, re-read at most every 5 s: the panel asks every
        second while it is open, and both only change on a dock or a plugin install (3.1.2)."""
        now = time.monotonic()
        if now - self._host_at >= 5.0 or not self._host_cache:
            self._host_at = now
            self._host_cache = {"device": device_name(), "coexist": self.coexist.status()}
        return self._host_cache

    async def get_state(self) -> Dict[str, Any]:
        host = await self._worker(self._host)
        return {"version": paths.VERSION, "codename": paths.CODENAME, "live": self.state,
                "gate": await self._worker(self._gate),
                "device": host["device"],
                "settings": self.settings.data, "profiles": self._profiles(),
                "coexist": host["coexist"]}

    def _profiles(self) -> Dict[str, Any]:
        app = (self.state or {}).get("app") or 0
        key, _ = self.settings.profile_for(app)
        return {"active": key, "game_key": profile_key(app), "names": {k: v["name"] for k, v in self.settings.data["profiles"].items()}}

    async def set_profile(self, scope: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        """scope "game": the running game's own profile (made from Default when missing);
        "default": every game without its own profile."""
        allowed = {k: v for k, v in (changes or {}).items() if k in ("fg", "base_fps", "objective")}
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            if scope == "game":
                app = (self.state or {}).get("app")
                key = self.settings.make_game_profile(app, (changes or {}).get("name", ""))
            else:
                key = "default"
            profile = (await self._worker(self.settings.update_profile, key, allowed)
                       if allowed else self.settings.data["profiles"][key])
        self.log.record("ui", "set-profile", key=key, **allowed)
        return {"key": key, "profile": profile}

    async def drop_game_profile(self) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            ok = await self._worker(self.settings.drop_game_profile, (self.state or {}).get("app"))
        return {"dropped": ok}

    async def set_section(self, section: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            value = await self._worker(self.settings.set_section, section, changes or {})
        self.log.record("ui", "set-section", section=section, **(changes or {}))
        return value

    # ------------------------------------------------------------------ engine
    async def engine_install(self) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            try:
                await self._worker(self.service.governor.stop, "install")
                result = await self._installer_worker(self.inst.install)
            except Exception as err:
                decky.logger.exception("KEDAVRA engine installation failed")
                result = {"ok": False, "error": f"{type(err).__name__}: {err}"}
            ok = result.get("ok", True) is not False
            if ok:
                await self._worker(self.coexist.mark_owner)
            self._host_cache = {}
            record = {"version": self.inst.bundled_version(), "boot_id": engine_gate.boot_id() if ok else "",
                      "error": "" if ok else str(result.get("log") or result.get("error") or "install failed")}
            try:
                await self._worker(write_json_atomic, self.data / "engine-install.json", record, self.owner)
            except OSError:
                pass
            self._gate_cache = {}
        self.log.record("engine", "install", **{k: v for k, v in result.items() if k != "message"})
        return result

    async def engine_uninstall(self) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            try:
                await self._worker(self.service.governor.stop, "uninstall")
                result = await self._installer_worker(self.inst.uninstall)
            finally:
                self._gate_cache = {}
                self._host_cache = {}
        self.log.record("engine", "uninstall", needs_reboot=result.get("needs_reboot"))
        return result

    async def reboot(self) -> Dict[str, Any]:
        self.log.record("engine", "reboot")
        return await self._worker(self.inst.reboot)

    async def diagnose(self):
        return await self._installer_worker(self.inst.diagnose)

    async def take_over(self) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            active = await self._worker(self.controller_lease.active)
            result = {"ok": active, "steps": ["Exclusive engine control acquired" if active else "Another GFG controller is active"]}
            self._host_cache = {}
            self.service.coord.take_over()
            self.log.record("coexist", "take-over", steps=result.get("steps"))
            return result

