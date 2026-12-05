# SPDX-License-Identifier: GPL-3.0-or-later
"""KEDAVRA control backend (vendored from GSF Kedavra, adapted for GFG Extreme).

The engine runs inside the patched Gamescope. This module only:
  * sets Gamescope convars with gamescopectl (kfg_multiplier, kfg_base_fps, kfg_post, kfg_hud,
    kfg_policy, kfg_trace, and Gamescope's own hdr_enabled);
  * reads the status file the engine rewrites every second, and reports the
    engine as running only while that file is fresh (never from settings alone);
  * starts and stops KMS-flip trace captures and analyses them with kfg_pacing.
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .install import clean_env

STATUS_STALE_S = 3.0


class Control:
    VARS = ("kfg_multiplier", "kfg_base_fps", "kfg_auto_floor", "kfg_hud", "kfg_policy")

    def __init__(self, home, plugin_dir, uid=1000, runner=subprocess.run, clock=time.time, sleep=time.sleep,
                 data=None):
        self.home = Path(home)
        self.plugin_dir = Path(plugin_dir)
        self.runtime = Path(f"/run/user/{uid}")
        self.data = Path(data) if data else self.home / ".local/share/kedavra"
        self.run = runner
        self.clock = clock
        self.sleep = sleep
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

    def set_var(self, name, value):
        """One convar, as the Policy Coordinator sends them (values validated by the engine too)."""
        if name not in self.VARS:
            raise ValueError(f"unknown convar {name}")
        value = str(value)
        if any(c in value for c in "\n\r\0") or len(value) > 512:
            raise ValueError(f"bad value for {name}")
        self._ctl(name, value)

    def set_multiplier(self, mult):
        mult = int(mult)
        if mult not in (0, 1, 2, 3):
            raise ValueError("multiplier must be 0 (off), 1 (auto), 2 or 3")
        if mult == 1:
            st = self.status()
            if st.get("fresh") and "auto" not in st:
                # A Gamescope from before auto mode reads 1 as "off".
                raise RuntimeError("The installed Gamescope KEDAVRA is older than the plugin and has no Auto mode: "
                                   "press Reinstall Gamescope KEDAVRA and reboot the Deck.")
        self._ctl("kfg_multiplier", mult)
        return {"multiplier": mult}

    def set_base_fps(self, fps):
        """Base frame cap the engine forces on the game before generation; 0 = automatic."""
        fps = int(fps)
        if fps != 0 and not 20 <= fps <= 240:
            raise ValueError("base fps must be 0 (auto) or 20..240")
        st = self.status()
        if st.get("fresh") and "base_fps" not in st:
            raise RuntimeError("The installed Gamescope KEDAVRA is older than the plugin and has no base FPS: "
                               "press Reinstall Gamescope KEDAVRA and reboot the Deck.")
        self._ctl("kfg_base_fps", fps)
        return {"base_fps": fps}

