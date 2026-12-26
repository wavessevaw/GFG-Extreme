"""Where GFG Eclipse keeps its files, and the release identity."""
from __future__ import annotations

from pathlib import Path

VERSION = "1.0.2"
CODENAME = ""
ECLIPSE_RUNTIMES = ("kedavra-1.0.0", "kedavra-1.0.1", "kedavra-" + VERSION)

# Eclipse data, separate from the stable editions. Owned by the desktop user.
DATA_DIRNAME = ".config/gfg-eclipse"
def data_dir(home: Path) -> Path:
    return Path(home) / DATA_DIRNAME


def runtime_dir(home: Path) -> Path:
    """Logs, telemetry and session history (rotated)."""
    return data_dir(home) / "runtime"
