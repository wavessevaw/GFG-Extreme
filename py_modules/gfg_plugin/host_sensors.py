"""Cheap, read-only host sensors for the Governor: temperature and GPU/CPU load.

Everything is read from sysfs/procfs without privileges or subprocesses, every path is optional,
and a missing sensor is reported as ``None`` rather than guessed.  ``HostSensors.sample`` is
called by the Governor loop at most every ``MIN_INTERVAL`` seconds, so the cost is a handful of
tiny file reads.
"""
from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


def _read(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None


def _num(path: Path) -> Optional[float]:
    text = _read(path)
    if text is None:
        return None
    try:
        value = float(text.split()[0])
        return value if math.isfinite(value) else None
    except (ValueError, IndexError):
        return None


class HostSensors:
    MIN_INTERVAL = 2.0
    DISCOVER_S = 60.0

    def __init__(
        self,
        *,
        hwmon_root: Path = Path("/sys/class/hwmon"),
        drm_root: Path = Path("/sys/class/drm"),
        proc_stat: Path = Path("/proc/stat"),
        clock=time.monotonic,
    ) -> None:
        self.hwmon_root, self.drm_root = Path(hwmon_root), Path(drm_root)
        self.proc_stat = Path(proc_stat)
        self.clock = clock
        self._last: Dict[str, Any] = {}
        self._last_at = -1e9
        self._cpu_prev: Optional[Tuple[int, int, Dict[str, Tuple[int, int]]]] = None
        self._hw: Optional[Tuple[float, list]] = None

    # ------------------------------------------------------------------ public
    def sample(self, force: bool = False) -> Dict[str, Any]:
        now = self.clock()
        if not force and 0 <= now - self._last_at < self.MIN_INTERVAL and self._last:
            return self._last
        self._last_at = now
        temp = self._temperature()
        value: Dict[str, Any] = {
            "temp_c": temp,
            **self._gpu(),
            **self._cpu(),
        }
        self._last = value
        return value

    # ------------------------------------------------------------- temperature
    def _hwmons(self):
        """The hwmon folders, globbed again every DISCOVER_S (3.2.2): a sample used to glob them
        twice and read every name file."""
        now = self.clock()
        if self._hw is None or now - self._hw[0] >= self.DISCOVER_S or now < self._hw[0]:
            try:
                found = sorted(self.hwmon_root.glob("hwmon*"))
            except OSError:
                found = []
            self._hw = (now, [(h, _read(h / "name")) for h in found])
        return self._hw[1]

    def _temperature(self) -> Optional[float]:
        """APU/GPU edge temperature in °C: the amdgpu hwmon, else k10temp."""
        best: Optional[float] = None
        for hwmon, name in self._hwmons():
            if name not in ("amdgpu", "k10temp"):
                continue
            raw = _num(hwmon / "temp1_input")
            if raw is None:
                continue
            value = raw / 1000.0
            if name == "amdgpu":
                return round(value, 1)
            best = round(value, 1)
        return best

    # --------------------------------------------------------------------- GPU
    def _gpu(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"gpu_busy_pct": None}
        try:
            devices = sorted(self.drm_root.glob("card*/device"))
        except OSError:
            devices = []
        for device in devices:
            busy = _num(device / "gpu_busy_percent")
            if busy is None:
                continue
            out["gpu_busy_pct"] = busy
            break
        return out

    # --------------------------------------------------------------------- CPU
    def _cpu(self) -> Dict[str, Any]:
        """Total and busiest-core utilisation since the previous sample (a CPU-bound game can show 40% total)."""
        text = _read(self.proc_stat)
        out: Dict[str, Any] = {"cpu_total_pct": None, "cpu_top_core_pct": None}
        if not text:
            return out
        cores: Dict[str, Tuple[int, int]] = {}
        total: Optional[Tuple[int, int]] = None
        for line in text.splitlines():
            if not line.startswith("cpu"):
                continue
            parts = line.split()
            try:
                values = [int(v) for v in parts[1:9]]
            except ValueError:
                continue
            if len(values) < 4 or any(v < 0 for v in values):
                continue
            idle = values[3] + (values[4] if len(values) > 4 else 0)
            busy_total = sum(values)
            if parts[0] == "cpu":
                total = (busy_total - idle, busy_total)
            else:
                cores[parts[0]] = (busy_total - idle, busy_total)
        if total is None:
            return out
        previous = self._cpu_prev
        self._cpu_prev = (total[0], total[1], cores)
        if previous is None:
            return out

        def pct(now_pair: Tuple[int, int], old_pair: Tuple[int, int]) -> Optional[float]:
            dt = now_pair[1] - old_pair[1]
            busy = now_pair[0] - old_pair[0]
            return round(100.0 * busy / dt, 1) if dt > 0 and 0 <= busy <= dt else None

        out["cpu_total_pct"] = pct(total, (previous[0], previous[1]))
        tops = [p for name, pair in cores.items() if name in previous[2] for p in [pct(pair, previous[2][name])] if p is not None]
        out["cpu_top_core_pct"] = max(tops) if tops else None
        return out

