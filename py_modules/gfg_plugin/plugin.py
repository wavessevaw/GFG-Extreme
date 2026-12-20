"""GFG Eclipse. Installs the reversible Kedavra runtime and controls presentation."""
from __future__ import annotations

import asyncio
import time
from pathlib import Path
from typing import Any, Dict

import decky  # provided by Decky Loader at runtime

from . import engine_gate, paths
from .activity_log import ActivityLog
from .coexist import Coexistence
from .host_sensors import device_name
from .kedavra.ctl import Control
from .kedavra.controller import ControllerLease
from .kedavra.install import Installer
from .eclipse import Eclipse
from .lite_hud import Hud
from .settings import Settings
from .user_files import ensure_dir, home_owner, write_json_atomic

PLUGIN_DIR = Path(__file__).resolve().parent.parent.parent


# Only values consumed by Dash. Keep the full diagnostic RPC and service
# snapshot intact, including presentation and timing counters.
_DASH_FIELDS = {
    "engine": ("state", "multiplier", "transfer", "input_assist", "input_source",
               "input_confidence", "input_braked", "input_retimed", "predict_delay_slots", "predict_cooldown"),
    "live": ("fps", "real", "pace", "paused"),
    "pilot": ("phase", "reason", "point"),
    "policy": ("state", "message"),
    "governor": ("tdp_w", "observed_tdp_w", "ceiling_w"),
    "sensors": ("temp_c", "fan_rpm", "cpu_top_core_pct", "gpu_busy_pct",
                "cpu_cap_khz", "cpu_max_khz"),
}


def _dash_view(snapshot):
    view = {k: snapshot[k] for k in ("game", "app", "refresh", "controller") if k in snapshot}
    for section, keys in _DASH_FIELDS.items():
        values = snapshot.get(section)
        if isinstance(values, dict):
            view[section] = {k: values[k] for k in keys if k in values}
    return view


class Plugin:
    async def _main(self) -> None:
        self.home = Path(decky.DECKY_USER_HOME)
        self.device = device_name()
        self.owner = home_owner(self.home)
        uid = self.owner[0] if self.owner else 1000
        self.data = paths.data_dir(self.home)
        self.runtime = paths.runtime_dir(self.home)
        ensure_dir(self.runtime, self.owner, stop=self.home)
        self.log = ActivityLog(self.runtime / "activity.jsonl", owner=self.owner)
        self.settings = Settings(self.data / "settings.json", self.owner)
        await self._worker(self.settings.save)
        self.ctl = Control(self.home, PLUGIN_DIR, uid=uid)
        self.controller_lease = ControllerLease("gfg")
        self.ctl.controller_lease = self.controller_lease
        self.inst = Installer(PLUGIN_DIR, self.home, uid=uid)
        self.coexist = Coexistence(self.home, owner=self.owner, version=paths.VERSION)
        self.ctl.control_guard = self.coexist.control_error
        self.service = Eclipse(self.settings, self.ctl,
                               journal=lambda kind, **f: self.log.record("policy", kind, **f))
        self.lock = asyncio.Lock()
        self._installer_lock = asyncio.Lock()
        self._gate_at, self._gate_cache = -1e9, {}
        self.state: Dict[str, Any] = {}
        self.hud = Hud()
        await self._worker(self.hud.hide)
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
                    self.state = await self._worker(self._control_tick)
            except Exception as error:
                self.state = {"game":False,"controller":"Control update failed"}
                decky.logger.warning(f"tick: {error}")
            await asyncio.sleep(max(0.2, 1.0 - (time.monotonic() - started)))

    def _control_tick(self):
        """One executor dispatch per tick; preserve order and the full 1 Hz control cadence."""
        if self._gate().get("state") == "ready":
            try:
                state = self.service.tick()
            except Exception:
                # Stop our own generation on protocol faults.
                try:
                    self.service.stop()
                finally:
                    self.hud.hide()
                raise
            try:
                self.hud.tick(self.settings.data["hud"], state)
            except Exception as error:
                # Presentation failures are isolated from the presentation clock.
                self.hud.hide()
                decky.logger.warning(f"hud: {error}")
            return state
        if self.hud.shown:
            self.hud.hide()
        return {}

    async def _installer_worker(self, fn, *args, **kwargs):
        # Installation and boot confirmation mutate the same mount/rollback
        # records. Serialize them separately from the realtime control tick.
        if not hasattr(self, "_installer_lock"):
            self._installer_lock = asyncio.Lock()
        async with self._installer_lock:
            return await self._worker(fn, *args, **kwargs)

    def _owns_engine(self):
        bundled = self.inst.bundled_version()
        return bool(bundled and bundled != "unknown" and self.inst.installed_version() == bundled)

    async def _health(self) -> None:
        # A boot that mounted KEDAVRA is confirmed only once its Gamescope writes status; an
        # unconfirmed boot is rolled back on the next boot.
        while not self.stopping:
            try:
                if await self._worker(self._owns_engine):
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
        try:
            async with self.lock:
                try:
                    await self._worker(self.hud.hide)
                finally:
                    await self._worker(self.service.stop)
        finally:
            if hasattr(self, "controller_lease"):
                await self._worker(self.controller_lease.release)
        self.log.record("plugin", "unload")

    async def _uninstall(self) -> None:
        await self._unload()
        # Never disable a different edition or standalone runtime.
        if await self._worker(self._owns_engine):
            await self._installer_worker(self.inst.uninstall)

    # ------------------------------------------------------------------ state
    def _gate(self) -> Dict[str, Any]:
        """First-run gate, re-checked at most every 5 s (findmnt is a subprocess)."""
        now = time.monotonic()
        cached = self._cached_gate(now)
        if cached is not None:
            return cached
        result = engine_gate.gate(self.inst.installed_version(), self.inst.bundled_version(),
                                            self.inst._mounted_ours(), engine_gate.boot_id(),
                                            engine_gate.read_record(self.data / "engine-install.json"),
                                            disabled=(self.inst.state / "disabled").exists())
        self._gate_cache = result
        self._gate_at = time.monotonic()
        return result

    def _cached_gate(self, now):
        result = self._gate_cache
        return result if result and 0 <= now - self._gate_at < 5.0 else None

    async def get_state(self, panel=False):
        gate = self._cached_gate(time.monotonic())
        if gate is None:
            async with self.lock:
                gate = await self._worker(self._gate)
        return {"version": paths.VERSION, "device": self.device, "mode": self.settings.data["mode"], "hud": self.settings.data["hud"],
                "input_assist": self.settings.data.get("input_assist", True),
                "gate": gate, "live": _dash_view(self.state) if panel is True else self.state}

    async def set_mode(self, mode):
        if mode not in ("autopilot", "off"):
            return {"ok":False, "error":"Unknown Eclipse setting"}
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            await self._worker(self.settings.set_mode, mode)
            if mode == "off":
                if (await self._worker(self._gate)).get("state") == "ready":
                    await self._worker(self.service.stop)
            return {"ok": True, "mode": mode}

    async def set_input_assist(self, enabled):
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            await self._worker(self.settings.set_input_assist, enabled)
            return {"ok": True, "input_assist": enabled}

    async def set_hud(self, enabled):
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            await self._worker(self.settings.set_hud, enabled)
            if not enabled:
                await self._worker(self.hud.hide)
            return {"ok": True, "hud": enabled}

    # ------------------------------------------------------------------ engine
    async def engine_install(self) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            try:
                await self._worker(self.hud.hide)
                conflict = await self._worker(self.coexist.control_error)
                if conflict:
                    raise RuntimeError(conflict)
                await self._worker(self.service.stop)
                result = await self._installer_worker(self.inst.install)
            except Exception as err:
                decky.logger.exception("KEDAVRA engine installation failed")
                result = {"ok": False, "error": f"{type(err).__name__}: {err}"}
            ok = result.get("ok", True) is not False
            if ok:
                await self._worker(self.coexist.mark_owner)
            record = {"version": self.inst.bundled_version(), "boot_id": engine_gate.boot_id() if ok else "",
                      "error": "" if ok else str(result.get("log") or result.get("error") or "install failed")}
            try:
                await self._worker(write_json_atomic, self.data / "engine-install.json", record, self.owner)
            except OSError:
                pass
            self._gate_cache = {}
        self.log.record("engine", "install", **{k: v for k, v in result.items() if k != "message"})
        return result

    async def reboot(self):
        if (await self._worker(self._gate)).get("state") != "reboot":
            return {"ok": False, "error": "No engine restart pending"}
        return await self._worker(self.inst.reboot)
