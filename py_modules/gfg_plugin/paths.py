"""Where GFG Extreme 3.0 keeps its files, and the release identity."""
from __future__ import annotations

from pathlib import Path

VERSION = "4.1.0-Lite"
CODENAME = ""

# 3.0 data (settings, learned power points, sessions, logs). Owned by the desktop user.
DATA_DIRNAME = ".config/gfg-extreme-lite"
# The HUD bitmap GFG Extreme publishes for the KEDAVRA Gamescope (kfg_hud). A path of its own,
# so a standalone GSF Kedavra plugin still running beside it cannot overwrite the picture.
HUD_PATH = Path("/dev/shm/gfg-extreme-lite-hud.raw")


def data_dir(home: Path) -> Path:
    return Path(home) / DATA_DIRNAME


def runtime_dir(home: Path) -> Path:
    """Logs, telemetry and session history (rotated)."""
    return data_dir(home) / "runtime"
