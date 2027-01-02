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

from . import direct, engine_gate, filters, paths
from .activity_log import ActivityLog
from .boost import Boost
from .coexist import Coexistence
from .cpu_freq import CpuFreqActuator
from .game_model import GameModelStore
from .governor_battery import read_battery
from .governor_power import SteamDeckPowerActuator
from .host_sensors import HostSensors, device_name
from .kedavra.ctl import Control
from .kedavra.controller import ControllerLease
from .kedavra.hud import Hud
from .kedavra.install import Installer, bench
from .legacy_cleanup import LegacyCleanup
from .migration import Migration
from .service import Service
from .settings import DEFAULT_PROFILE, Settings, profile_key
from .split_control import SplitControl
from .gpu_clock import GpuClock
from .gpu_clock_control import GpuClockControl
from .steamos_gpu import SteamOSGpuBackend
from .steamos_tdp import SteamOSManagerTdp
from .telemetry import Telemetry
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
        self.telemetry = Telemetry(self.runtime / "telemetry", self.owner)
        self.settings = Settings(self.data / "settings.json", self.owner)
        self.migration_report = read_json(self.data / "migration-report.json")
        self.legacy = LegacyCleanup(self.home, owner=self.owner)
        await self._worker(self._first_start)
        self.telemetry.level = self.settings.data["telemetry"]["level"]
        self.ctl = Control(self.home, PLUGIN_DIR, uid=uid, data=self.runtime)
        self.controller_lease = ControllerLease("gfg")
        self.ctl.controller_lease = self.controller_lease
        self.inst = Installer(PLUGIN_DIR, self.home, uid=uid)
        self.coexist = Coexistence(self.home, owner=self.owner, version=paths.VERSION)
        self.ctl.control_guard = self.coexist.control_error
        manager = SteamOSManagerTdp(home=str(self.home))
        actuator = SteamDeckPowerActuator(manager=manager, marker=self.runtime / "tdp-cap.json")
        actuator.journal = lambda kind, **f: self.log.record("power", kind, **f)
        model = GameModelStore(self.data / "game-models.json", owner=self.owner)
        cpu = CpuFreqActuator(marker=self.runtime / "cpu-cap.json")
        cpu.journal = lambda kind, **f: self.log.record("power", kind, **f)
        split = SplitControl(cpu, self.data / "power-split.json", self.owner,
                             journal=lambda kind, **f: self.log.record("split", kind, **f))
        # SteamOSManager's manual GPU clock (the QAM slider) runs on the user's session bus.
        gpu = GpuClock(SteamOSGpuBackend(home=str(self.home)), writes_enabled=True,
                       receipt_path=self.runtime / "gpu-clock.json")
        gclock = GpuClockControl(gpu, journal=lambda kind, **f: self.log.record("gpu-clock", kind, **f))
        self.service = Service(
            settings=self.settings, ctl=self.ctl, actuator=actuator, model=model, sensors=HostSensors(),
            battery=read_battery, hud=Hud(paths.HUD_PATH), hud_path=str(paths.HUD_PATH),
            journal=lambda src, kind, **f: self.log.record(src, kind, **f), telemetry=self.telemetry,
            split=split, gclock=gclock,
            boost=Boost(self.ctl, journal=lambda kind, **f: self.log.record("boost", kind, **f)))
        if self.owner and self.owner[0] >= 1000:
            from .resource_optimizer import Optimizer
            self.service.optimizer = Optimizer(self.owner[0])
        self.lock = asyncio.Lock()
        self._installer_lock = asyncio.Lock()
        self._gate_at, self._gate_cache = -1e9, {}
        self._host_at, self._host_cache = -1e9, {}
        self.state: Dict[str, Any] = {}
        self.stopping = False
        loop = asyncio.get_event_loop()
        self.tasks = [loop.create_task(self._loop()), loop.create_task(self._health())]
        self.log.record("plugin", "start", version=paths.VERSION)
        self._direct_registered = await self._worker(self._register_direct)

    def _register_direct(self):
        try:
            if (self.inst.bundled_version() == "kedavra-" + paths.VERSION
                    and self.inst.installed_version() == self.inst.bundled_version()
                    and self.controller_lease.active()):
                return direct.register(self.home, PLUGIN_DIR)
        except (OSError, RuntimeError, ValueError):
            pass
        return False

    def _first_start(self) -> None:
        mig = Migration(self.home, self.data, self.owner)
        if mig.needed(self.settings):
            try:
                self.migration_report = mig.run(self.settings)
                self.log.record("migration", "done", profiles=len(self.migration_report.get("profiles", [])),
                                backup=self.migration_report.get("backup"))
            except Exception as error:  # a broken 2.x file never blocks 3.0 from starting
                self.log.record("migration", "failed", error=str(error))
                self.settings.save()
        elif not self.settings.exists:
            self.settings.save()
        marker = self.data / "legacy-cleanup.json"
        if not marker.exists() and not self.legacy.pending()["clean"]:
            result = self.legacy.run(system_state=True)
            write_json_atomic(marker, {"time": time.time(), **result}, self.owner)
            self.log.record("legacy", "cleanup", ok=result["ok"], steps=len(result["steps"]))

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
                    self.state = await self._worker(self.service.tick)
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
            if getattr(self, "_blade_selected", False):
                try:
                    await self._write_blade(False)
                except (OSError, RuntimeError, subprocess.SubprocessError) as err:
                    self.log.record("blade", "disable", ok=False, error=str(err))
            await self._worker(self.service.stop)
        await self._worker(self.telemetry.flush)
        if getattr(self,"_direct_registered",False):
            await self._worker(direct.register, self.home, PLUGIN_DIR, True)
            self._direct_registered = False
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

    async def get_sr_policy(self, apps) -> Dict[str, Any]:
        """Read only the policy needed to undo existing Steam overrides."""
        data = self.settings.data
        profiles = {}
        for app in apps:
            key = f"app:{app}"
            core = data["profiles"].get(key, {}).get("core") or {}
            if "super_resolution" in core:
                profiles[key] = {"core": {"super_resolution": core["super_resolution"]}}
        return {"settings": {"engine": {"super_resolution": data["engine"]["super_resolution"]},
                             "profiles": profiles}}

    def _panel_info(self):
        return self._host(), self._gate()

    async def get_state(self, panel: bool = False) -> Dict[str, Any]:
        now = time.monotonic()
        if (self._host_cache and self._gate_cache and now - self._host_at < 5.0
                and now - self._gate_at < 5.0):
            host, gate = self._host_cache, self._gate_cache
        else:
            host, gate = await self._worker(self._panel_info)
        # Hidden launch hooks and older frontends keep the complete API.
        # The visible panel needs just its editable profiles, even for
        # libraries with thousands of stored benchmarks and SR entries.
        settings = self.settings.data
        profiles = self._profiles(panel)
        if panel:
            scoped = {key: settings["profiles"][key] for key in profiles["names"]}
            settings = {key: value for key, value in settings.items()
                        if key not in ("profiles", "benchmarks", "sr_profiles")}
            settings["profiles"] = scoped
        return {"directReady": bool(getattr(self,"_direct_registered",False)), "version": paths.VERSION, "codename": paths.CODENAME, "live": self.state,
                "gate": gate,
                "device": host["device"],
                "settings": settings, "profiles": profiles,
                "migration": self.migration_report, "coexist": host["coexist"],
                "capture": self.ctl._capture_info()}

    def _profiles(self, panel: bool = False) -> Dict[str, Any]:
        app = (self.state or {}).get("app") or 0
        profiles = self.settings.data["profiles"]
        game_key = profile_key(app)
        key = game_key if game_key and game_key in profiles else DEFAULT_PROFILE
        keys = (DEFAULT_PROFILE, key) if panel else profiles
        names = {k: profiles[k]["name"] for k in keys if k in profiles}
        return {"active": key, "game_key": game_key, "names": names}

    async def set_blade(self, enabled: bool) -> Dict[str, Any]:
        if not isinstance(enabled, bool):
            raise ValueError("Blade expects an on/off selection")
        async with self.lock:
            if self.stopping:
                raise RuntimeError("Plugin is stopping")
            await self._write_blade(enabled)
            await self._worker(self.settings.set_section, "engine", {"blade": enabled})
        return {"requested": enabled}

    async def _write_blade(self, enabled: bool) -> None:
        status = await self._worker(self.ctl.status)
        if not (status.get("fresh") and status.get("blade_capable")):
            raise RuntimeError("Kedavra Blade requires a compatible Gamescope runtime. Install it in Setup and reboot.")
        await self._worker(self.ctl.set_var, "kfg_blade", int(enabled))

    async def set_core(self, key: str, technology: str, enabled: bool) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                raise RuntimeError("Plugin is stopping")
            current = self._profiles()["active"]
            if current != key:
                raise ValueError("Game profile changed. Open Dash and try again.")
            await self._worker(self.settings.set_core, key, technology, enabled)
            if technology == "blade":
                # Dispatch the selected value immediately under the same lock
                # as the service tick. Keep the saved preference on failure;
                # the regular service reconciliation retries it.
                try:
                    await self._write_blade(enabled)
                except (RuntimeError, OSError, subprocess.SubprocessError) as err:
                    self.log.record("blade", "command", ok=False, error=str(err))
                    raise RuntimeError(f"Blade preference saved; command not acknowledged: {err}") from err
            # Settings are committed first. Disarm a launch that was prepared
            # before OFF, even when the next service tick has not run yet.
            resolution = self.service.resolution
            if resolution.app and not resolution.enabled(resolution.app):
                try:
                    await self._worker(resolution.stop)
                except (RuntimeError, OSError):
                    # The service retries disarming; never undo the saved OFF.
                    pass
            settings = self.settings.data
        return {"requested": enabled, "settings": settings}

    async def get_catalog(self) -> Dict[str, Any]:
        return filters.catalog()

    async def set_profile(self, scope: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        """scope "game": the running game's own profile (made from Default when missing);
        "default": every game without its own profile."""
        allowed = {k: v for k, v in (changes or {}).items() if k in ("fg", "base_fps", "objective", "filters")}
        if "filters" in allowed and isinstance(allowed["filters"], str):
            allowed["filters"] = filters.preset(allowed["filters"])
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

    async def sr_launch(self, app: int) -> bool:
        async with self.lock:
            if self.stopping:
                return False
            return await self._worker(self.service.resolution.launch, app)

    async def set_section(self, section: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            value = await self._worker(self.settings.set_section, section, changes or {})
            if section == "telemetry":
                self.telemetry.level = value["level"]
        self.log.record("ui", "set-section", section=section, **(changes or {}))
        return value

    # ------------------------------------------------------------------ engine
    async def engine_install(self) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            try:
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
                result = await self._installer_worker(self.inst.uninstall)
            finally:
                self._gate_cache = {}
                self._host_cache = {}
        self.log.record("engine", "uninstall", needs_reboot=result.get("needs_reboot"))
        return result

    async def reboot(self) -> Dict[str, Any]:
        self.log.record("engine", "reboot")
        return await self._worker(self.inst.reboot)

    async def diagnose(self) -> Dict[str, Any]:
        def inspect():
            d = self.inst.diagnose()
            d["bundled"] = self.inst.bundled_version()
            d["installed"] = self.inst.installed_version()
            return d
        d = await self._installer_worker(inspect)
        d["legacy"] = await self._worker(self.legacy.pending)
        return d

    async def run_bench(self) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            return await self._worker(bench, PLUGIN_DIR, self.runtime)

    async def save_report(self) -> Dict[str, Any]:
        extra = [(f"gfg/{p.name}", p) for p in self.telemetry.files()]
        for name in ("activity.jsonl",):
            if (self.runtime / name).exists():
                extra.append((f"gfg/{name}", self.runtime / name))
        for name in ("settings.json", "migration-report.json", "legacy-cleanup.json"):
            if (self.data / name).exists():
                extra.append((f"gfg/{name}", self.data / name))
        snap = self.runtime / "state.json"
        try:
            snap.write_text(json.dumps(self.state, default=str, indent=1))
            extra.append(("gfg/state.json", snap))
        except OSError:
            pass
        return await self._worker(self.inst.report, self.runtime, None, "GFG-Extreme-report", extra)

    async def start_capture(self, label: str = "run") -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            return await self._worker(self.ctl.start_capture, label)

    async def stop_capture(self) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            return await self._worker(self.ctl.stop_capture)

    async def list_captures(self):
        return await self._worker(self.ctl.list_captures)

    async def get_logs(self) -> str:
        return await self._worker(self.ctl.logs)

    # ------------------------------------------------------------------ coexistence / legacy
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

    async def legacy_cleanup(self) -> Dict[str, Any]:
        async with self.lock:
            if self.stopping:
                return {"ok": False, "error": "Plugin is stopping"}
            result = await self._worker(self.legacy.run, system_state=False)
            self.log.record("legacy", "cleanup-manual", ok=result["ok"])
            return result
