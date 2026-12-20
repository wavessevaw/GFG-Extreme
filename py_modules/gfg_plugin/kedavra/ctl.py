# SPDX-License-Identifier: GPL-3.0-or-later
"""Read fresh compositor status and apply generation policy."""
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from .install import clean_env

STATUS_STALE_S = 3.0


class Control:
    VARS = ("kfg_multiplier", "kfg_base_fps", "kfg_auto_floor", "kfg_policy")

    def __init__(self, home, plugin_dir, uid=1000, runner=subprocess.run, clock=time.time):
        self.home = Path(home)
        self.plugin_dir = Path(plugin_dir)
        self.runtime = Path(f"/run/user/{uid}")

        self.run = runner
        self.clock = clock

        self.uid = uid
        # The KEDAVRA gamescopectl speaks the same protocol; prefer it once installed.
        self.ctl_candidates = [Path("/var/lib/kedavra/runtime/bin/gamescopectl")]

    # ------------------------------------------------------------ gamescopectl

    def _env(self):
        env = clean_env()
        env["XDG_RUNTIME_DIR"] = str(self.runtime)
        env.setdefault("GAMESCOPE_WAYLAND_DISPLAY", "gamescope-0")
        return env

    def _ctl(self, *args):
        guard = getattr(self, "control_guard", None)
        error = guard() if guard else ""
        if error:
            raise RuntimeError(error)
        lease = getattr(self, "controller_lease", None)
        if lease is not None:
            with lease.command():
                return self._ctl_owned(*args)
        return self._ctl_owned(*args)

    def _ctl_owned(self, *args):
        exe = next((str(p) for p in self.ctl_candidates if p.exists()), None) or shutil.which("gamescopectl") or "gamescopectl"
        r = self.run([exe, *map(str, args)], env=self._env(), capture_output=True, text=True, timeout=5)
        if r.returncode != 0:
            raise RuntimeError(f"gamescopectl {' '.join(map(str, args))}: {(r.stderr or r.stdout).strip() or r.returncode}")
        return r.stdout

    # ------------------------------------------------------------ status

    def status(self):
        path = self.runtime / "kedavra-status.json"
        out = {"engine": "absent", "fresh": False}
        try:
            # Engine replaces its JSON atomically. Read contents and metadata
            # from the same inode so a stale record cannot inherit a fresh mtime.
            with path.open("r", encoding="utf-8") as handle:
                raw = handle.read(1024 * 1024 + 1)
                age = self.clock() - os.fstat(handle.fileno()).st_mtime
            if len(raw) > 1024 * 1024:
                raise ValueError("oversized engine status")
            st = json.loads(raw)
            if not isinstance(st, dict):
                raise ValueError("invalid engine status object")
        except (OSError, ValueError, UnicodeError):
            out["message"] = "Gamescope KEDAVRA is not running: no engine status (stock Gamescope, or the engine is not installed)."
            return out
        out.update(st)
        out["age_s"] = round(age, 1)
        out["fresh"] = -1.0 <= age <= STATUS_STALE_S
        out["engine"] = "running" if out["fresh"] else "stale"
        if not out["fresh"]:
            out["message"] = "Engine status is stale: Gamescope KEDAVRA does not respond."
        return out

    def input_assist(self, enabled):
        # Independent from the cap/policy acknowledgement transaction.
        if not isinstance(enabled, bool):
            raise ValueError("Invalid input assist state")
        self._ctl("kfg_input_assist", int(enabled))

    def set_var(self, name, value):
        """One convar, as the Policy Coordinator sends them (values validated by the engine too)."""
        if name not in self.VARS:
            raise ValueError(f"unknown convar {name}")
        value = str(value)
        if any(c in value for c in "\n\r\0") or len(value) > 512:
            raise ValueError(f"bad value for {name}")
        self._ctl(name, value)

