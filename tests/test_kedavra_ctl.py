# SPDX-License-Identifier: GPL-3.0-or-later
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "py_modules"))
from gfg_plugin.kedavra import ctl as kedavra_ctl  # noqa: E402

KEDAVRA = HERE.parent  # tools/kfg_pacing.py is vendored at the repo root


class Recorder:
    def __init__(self):
        self.calls = []

    def __call__(self, argv, **kw):
        self.calls.append(argv)
        self.envs = getattr(self, "envs", []) + [kw.get("env")]
        if argv[0].endswith("python3") or argv[0] == sys.executable:
            return subprocess.run(argv, **kw)
        return subprocess.CompletedProcess(argv, 0, "", "")


class ControlTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.now = 1000.0
        self.rec = Recorder()
        plugin = self.tmp / "plugin"
        (plugin / "bin").mkdir(parents=True)
        self.ctl = kedavra_ctl.Control(self.tmp / "home", plugin, runner=self.rec, clock=lambda: self.now)
        self.ctl.runtime = self.tmp / "run"
        self.ctl.runtime.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_absent_engine_is_not_reported_running(self):
        s = self.ctl.status()
        self.assertEqual(s["engine"], "absent")
        self.assertFalse(s["fresh"])

    def test_stale_status_is_not_running(self):
        p = self.ctl.runtime / "kedavra-status.json"
        p.write_text(json.dumps({"multiplier": 3, "state": "active"}))
        os.utime(p, (self.now - 10, self.now - 10))
        s = self.ctl.status()
        self.assertEqual(s["engine"], "stale")
        os.utime(p, (self.now - 1, self.now - 1))
        s = self.ctl.status()
        self.assertEqual(s["engine"], "running")
        self.assertEqual(s["multiplier"], 3)

    def test_invalid_or_future_status_cannot_be_fresh(self):
        p = self.ctl.runtime / "kedavra-status.json"
        for value in ([], 5, "invalid", None):
            p.write_text(json.dumps(value))
            os.utime(p, (self.now, self.now))
            self.assertFalse(self.ctl.status()["fresh"])
        p.write_text(json.dumps({"state": "active"}))
        os.utime(p, (self.now+100, self.now+100))
        self.assertFalse(self.ctl.status()["fresh"])

    def test_gamescopectl_does_not_inherit_decky_libraries(self):
        os.environ["LD_LIBRARY_PATH"] = "/tmp/_MEI1234"
        try:
            self.ctl.set_var("kfg_multiplier",2)
        except Exception:
            pass
        finally:
            del os.environ["LD_LIBRARY_PATH"]
        env = self.rec.envs[0]
        self.assertIsNotNone(env)
        self.assertNotIn("LD_LIBRARY_PATH", env)

if __name__ == "__main__":
    unittest.main()

class AllowlistTest(unittest.TestCase):
    def test_only_four_engine_commands(self):
        self.assertEqual(set(kedavra_ctl.Control.VARS),{"kfg_multiplier","kfg_base_fps","kfg_auto_floor","kfg_policy"})
        c=kedavra_ctl.Control(Path("/tmp"),Path("/tmp"))
        with self.assertRaises(ValueError): c.set_var("kfg_hud","path")
        with self.assertRaises(ValueError): c.set_var("kfg_sr",1)
