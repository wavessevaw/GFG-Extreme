import importlib
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import helpers
from gfg_plugin.coexist import Coexistence


class CheckCompanion(unittest.TestCase):
    def test_hot_cache_rechecks_both_identity_and_companion_file(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            root = base / "homebrew/plugins"
            root.mkdir(parents=True)
            c = Coexistence(base)
            self.assertEqual(c.control_error(), "")
            plugin = root / "External"
            plugin.mkdir()
            p = plugin / "plugin.json"
            p.write_text('{"name":"Otherxx"}')
            stamp = p.stat().st_mtime_ns
            with patch("gfg_plugin.coexist.json.load", wraps=json.load) as read:
                for _ in range(5):
                    self.assertEqual(c.control_error(), "")
                self.assertEqual(read.call_count, 1)
            tmp = plugin / "new"
            tmp.write_text('{"name":"KEDAVRA"}')
            os.utime(tmp, ns=(stamp,stamp))
            tmp.replace(p)
            self.assertIn("1.6.1", c.control_error())
            mod = plugin / "py_modules/kedavra_controller.py"
            mod.parent.mkdir()
            mod.touch()
            self.assertEqual(c.control_error(), "")
            mod.unlink()
            self.assertIn("1.6.1", c.control_error())
            p.write_text('{"name":"External"}')
            self.assertEqual(c.control_error(), "")
            p.write_text('{"name":"GSF Kedavra"}')
            self.assertIn("1.6.1", c.control_error())
            p.unlink()
            self.assertEqual(c.control_error(), "")
            self.assertFalse(c._manifests)


class Panel(unittest.IsolatedAsyncioTestCase):
    async def test_complete_and_compact_state(self):
        import time
        with patch.dict(sys.modules, {"decky": types.SimpleNamespace(logger=logging.getLogger("lite-panel"))}):
            plugin = importlib.import_module("gfg_plugin.plugin").Plugin()
        plugin._gate_cache = {"state":"ready"}
        plugin._gate_at = time.monotonic()
        plugin.device = "Steam Deck OLED"
        plugin.settings = types.SimpleNamespace(data={"mode":"balanced","hud":True})
        plugin.state = {"game":True, "dock":False, "engine":{"state":"active","transfer":"pq",
                        "multiplier":3, "cap_fps":30, "flip_gen":42, "motion_lock":2, "pulse_lead_samples":41}, "governor":{"tdp_w":None,
                        "observed_tdp_w":8.5, "journal":[1,2]}, "live":{"fps":0,"pace":.97},
                        "sensors":{"fan_rpm":0}, "power":{"energy_uwh":42}}
        complete = await plugin.get_state()
        compact = await plugin.get_state(True)
        self.assertIn("power",complete["live"])
        self.assertNotIn("power",compact["live"])
        self.assertEqual(compact["live"]["engine"], {"state":"active","transfer":"pq","multiplier":3,"cap_fps":30,"motion_lock":2})
        self.assertEqual(complete["live"]["engine"]["pulse_lead_samples"],41)
        self.assertEqual(compact["live"]["governor"], {"tdp_w":None,"observed_tdp_w":8.5})
        self.assertEqual(compact["live"]["live"]["fps"],0)
        self.assertEqual(compact["live"]["sensors"]["fan_rpm"],0)
        self.assertEqual(await plugin.get_state(),complete)
        self.assertEqual(await plugin.get_state(False),complete)
