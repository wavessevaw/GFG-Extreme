"""Where GFG Eclipse keeps its files, and the release identity."""
from __future__ import annotations

from pathlib import Path

VERSION = "3.0.0"
CODENAME = "Direct"
ECLIPSE_RUNTIMES = ("kedavra-1.0.0", "kedavra-1.0.1", "kedavra-1.0.2",
                    "kedavra-2.0.0-beta.1", "kedavra-2.0.0-beta.2",
                    "kedavra-2.0.0-beta.3", "kedavra-2.0.0-beta.4",
                    "kedavra-2.0.0", "kedavra-2.0.1-test.1", "kedavra-3.0.0", "kedavra-3.0.1-test.1", "kedavra-3.0.1-test.2", "kedavra-3.0.1-test.3", "kedavra-3.0.0-interp.1", "kedavra-3.0.0-interp.2", "kedavra-3.0.0-direct.1", "kedavra-" + VERSION + "+direct")

# Eclipse data, separate from the stable editions. Owned by the desktop user.
DATA_DIRNAME = ".config/gfg-eclipse"
def data_dir(home: Path) -> Path:
    return Path(home) / DATA_DIRNAME


def runtime_dir(home: Path) -> Path:
    """Logs, telemetry and session history (rotated)."""
    return data_dir(home) / "runtime"
