import tempfile
import unittest
from pathlib import Path

import helpers  # noqa: F401

from gfg_plugin.host_sensors import HostSensors


class HostSensorsTest(unittest.TestCase):
    def test_reads_and_reuses_discovered_hwmons(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for i, (name, files) in enumerate([("acpitz", {"temp1_input": "40000"}),
                                               ("steamdeck_hwmon", {"fan1_input": "3100"}),
                                               ("amdgpu", {"temp1_input": "61500"})]):
                h = root / "hwmon" / f"hwmon{i}"
                h.mkdir(parents=True)
                (h / "name").write_text(name + "\n")
                for f, v in files.items():
                    (h / f).write_text(v + "\n")
            t = [0.0]
            s = HostSensors(hwmon_root=root / "hwmon", drm_root=root / "drm", power_supply_root=root / "ps",
                            proc_stat=root / "stat", clock=lambda: t[0])
            v = s.sample()
            self.assertEqual((v["temp_c"], v["fan_rpm"]), (61.5, 3100.0))
            (root / "hwmon/hwmon2/temp1_input").write_text("70000\n")
            (root / "hwmon/hwmon2/name").write_text("renamed\n")  # names are not read again until rediscovery
            t[0] = 3.0
            self.assertEqual(s.sample()["temp_c"], 70.0)
            t[0] = 3.0 + HostSensors.DISCOVER_S
            self.assertIsNone(s.sample()["temp_c"])  # rediscovered: no amdgpu or k10temp hwmon left

    def test_nonfinite_and_truncated_sensor_values(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            h = root / "hwmon/hwmon0"
            h.mkdir(parents=True)
            (h/"name").write_text("amdgpu")
            (h/"temp1_input").write_text("nan")
            (root/"stat").write_text("cpu 1 2\ncpu0 1 2\n")
            s = HostSensors(hwmon_root=root/"hwmon", drm_root=root/"drm",
                            power_supply_root=root/"ps", proc_stat=root/"stat")
            v = s.sample()
            self.assertIsNone(v["temp_c"])
            self.assertIsNone(v["cpu_total_pct"])

    def test_cpu_clock_is_read_only_and_cached(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            clock = [0.0]
            s = HostSensors(hwmon_root=root / "hwmon", drm_root=root / "drm", power_supply_root=root / "ps", proc_stat=root / "stat", cpufreq_root=root, clock=lambda: clock[0])
            (root / "scaling_max_freq").write_text("2500000")
            (root / "cpuinfo_max_freq").write_text("3500000")
            self.assertEqual(s.sample()["cpu_cap_khz"],2500000)
            self.assertEqual(s.sample()["cpu_max_khz"],3500000)
            (root / "scaling_max_freq").write_text("3500000")
            self.assertEqual(s.sample()["cpu_cap_khz"],2500000)
            clock[0] = 3.0
            self.assertEqual(s.sample()["cpu_cap_khz"],3500000)
            (root / "scaling_max_freq").unlink()
            self.assertIsNone(s.sample(force=True)["cpu_cap_khz"])

    def test_lite_does_not_duplicate_battery_reads(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            s = HostSensors(hwmon_root=root, drm_root=root, power_supply_root=root, proc_stat=root/"stat", cpufreq_root=root, include_battery=False)
            with patch.object(s,"_battery",side_effect=AssertionError("duplicate battery read")):
                self.assertNotIn("battery_pct",s.sample(force=True))

    def test_lite_gpu_clock_not_read_and_device_recovers(self):
        from unittest.mock import patch
        from gfg_plugin import host_sensors
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            first = root / "drm/card0/device"
            first.mkdir(parents=True)
            (first / "gpu_busy_percent").write_text("70")
            (first / "pp_dpm_sclk").write_text("0: 1000Mhz *")
            s = HostSensors(drm_root=root / "drm", hwmon_root=root / "hwmon",
                            include_gpu_clock=False)
            original = host_sensors._read
            with patch.object(host_sensors, "_read", wraps=original) as read:
                self.assertEqual(s._gpu(), {"gpu_busy_pct": 70.0, "gpu_clock_mhz": None})
                (first / "gpu_busy_percent").write_text("45")
                self.assertEqual(s._gpu()["gpu_busy_pct"], 45.0)
                (first / "gpu_busy_percent").unlink()
                second = root / "drm/card1/device"
                second.mkdir(parents=True)
                (second / "gpu_busy_percent").write_text("60")
                self.assertEqual(s._gpu()["gpu_busy_pct"], 60.0)
                self.assertFalse(any(call.args[0].name == "pp_dpm_sclk" for call in read.call_args_list))
            full = HostSensors(drm_root=root / "drm")
            (second / "pp_dpm_sclk").write_text("0: 1000Mhz *")
            self.assertEqual(full._gpu()["gpu_clock_mhz"], 1000.0)
