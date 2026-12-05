"""Prevent two incompatible controllers from writing the same engine."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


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


class Coexistence:
    def __init__(self, home: Path, var_root: Path = Path("/var/lib/kedavra"),
                 owner: Optional[Tuple[int, int]] = None, version: str = "") -> None:
        self.home = Path(home)
        self.var = Path(var_root)
        self.owner = owner
        self.version = version
        self.standalone_settings = self.home / ".local/share/kedavra/settings.json"

    def mark_owner(self) -> None:
        try:
            self.var.mkdir(parents=True, exist_ok=True)
            (self.var / OWNER_FILE).write_text(f"gfg-extreme {self.version}\n")
        except OSError:
            pass

    def control_error(self) -> str:
        for plugin in find_standalone(self.home):
            if not (Path(plugin["dir"]) / "py_modules/kedavra_controller.py").is_file():
                return "Update installed standalone Kedavra to companion 1.6.1. Its older controller cannot share Gamescope safely."
        return ""

