"""Where GFG Extreme 3.0 keeps its files, and the release identity."""
from __future__ import annotations

from pathlib import Path

VERSION = "4.1.3-Lite.predictive.5"
CODENAME = ""

# 3.0 data (settings, learned power points, sessions, logs). Owned by the desktop user.
DATA_DIRNAME = ".config/gfg-extreme-lite"
def data_dir(home: Path) -> Path:
    return Path(home) / DATA_DIRNAME


def runtime_dir(home: Path) -> Path:
    """Logs, telemetry and session history (rotated)."""
    return data_dir(home) / "runtime"
