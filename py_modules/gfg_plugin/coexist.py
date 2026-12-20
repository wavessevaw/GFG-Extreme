"""Living next to the standalone GSF Kedavra plugin.

Both plugins drive the same engine: the patched Gamescope installed in /var/lib/kedavra. GFG
Extreme 3.0 carries the same engine and takes it over safely:

  * GFG publishes its HUD at its own path and points kfg_hud there, so the standalone
    plugin's HUD file cannot replace the picture;
  * the Policy Coordinator notices another tool changing the engine's settings (conflict)
    and backs off instead of fighting;
  * "Take over" turns the standalone plugin's HUD off in its own settings (a backup is kept)
    and records GFG Extreme as the engine's owner; Decky keeps the plugin installed, the
    player can remove it from Decky.

Warning shown in the panel: uninstalling the standalone plugin from Decky runs its own
uninstall, which disables the shared engine; GFG then offers "Reinstall engine".
"""
from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .user_files import own, write_json_atomic

STANDALONE_NAMES = ("GSF Kedavra", "KEDAVRA")
OWNER_FILE = "owner"


def find_standalone(home: Path) -> List[Dict[str, Any]]:
    out = []
    plugins = Path(home) / "homebrew" / "plugins"
    try:
        dirs = sorted(p for p in plugins.iterdir() if p.is_dir())
    except OSError:
        return out
    for d in dirs:
        try:
            manifest = json.loads((d / "plugin.json").read_text())
        except (OSError, ValueError):
            continue
        if manifest.get("name") in STANDALONE_NAMES:
            version = None
            try:
                version = json.loads((d / "package.json").read_text()).get("version")
            except (OSError, ValueError):
                pass
            out.append({"dir": str(d), "name": manifest.get("name"), "version": version})
    return out


def _identity(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


class Coexistence:
    def __init__(self, home: Path, var_root: Path = Path("/var/lib/kedavra"),
                 owner: Optional[Tuple[int, int]] = None, version: str = "") -> None:
        self.home = Path(home)
        self.var = Path(var_root)
        self.owner = owner
        self.version = version
        self._manifests = {}
        self.standalone_settings = self.home / ".local/share/kedavra/settings.json"

    def engine_owner(self) -> Optional[str]:
        try:
            return (self.var / OWNER_FILE).read_text().strip() or None
        except OSError:
            return None

    def mark_owner(self) -> None:
        try:
            self.var.mkdir(parents=True, exist_ok=True)
            (self.var / OWNER_FILE).write_text(f"gfg-extreme {self.version}\n")
        except OSError:
            pass

    def control_error(self) -> str:
        # No TTL on compatibility: discover additions/removals on *every*
        # check. Cache only the parsed identity of the exact manifest.
        current = {}
        plugins = self.home / "homebrew" / "plugins"
        try:
            with os.scandir(plugins) as entries:
                for entry in entries:
                    try:
                        if not entry.is_dir():
                            continue
                        manifest = os.path.join(entry.path, "plugin.json")
                        identity = _identity(os.stat(manifest))
                        cached = self._manifests.get(manifest)
                        if cached is None or cached[0] != identity:
                            with open(manifest, encoding="utf-8") as file:
                                identity = _identity(os.fstat(file.fileno()))
                                data = json.load(file)
                                if not isinstance(data, dict):
                                    continue
                                other = data.get("name")
                                if self.version.startswith("1.0.0-eclipse.") and other in (
                                        "GFG Extreme", "GFG Extreme Pro", "GFG Extreme Lite", *STANDALONE_NAMES):
                                    return f"Remove {other} from Decky and reboot before using Eclipse."
                                cached = identity, other in STANDALONE_NAMES
                        current[manifest] = cached
                    except (OSError, ValueError):
                        continue
        except OSError:
            self._manifests = {}
            return ""
        self._manifests = current
        for manifest, (_, standalone) in current.items():
            if standalone and not (Path(manifest).parent / "py_modules/kedavra_controller.py").is_file():
                return "Update installed standalone Kedavra to companion 1.6.1. Its older controller cannot share Gamescope safely."
        return ""

