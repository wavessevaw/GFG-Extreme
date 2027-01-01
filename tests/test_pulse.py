"""Eclipse migration, display fields and read-only input."""
from pathlib import Path
import json
import tempfile
import unittest
import helpers
from gfg_plugin.settings import Settings
from gfg_plugin.eclipse import Eclipse
from gfg_plugin.kedavra.ctl import Control
from gfg_plugin.engine_gate import gate


class PulseTest(unittest.TestCase):
    def test_test1_opt_out_has_no_hidden_effect_after_update(self):
        with tempfile.TemporaryDirectory() as root:
            p=Path(root)/"settings.json"
            for mode in ("autopilot","off"):
                p.write_text(json.dumps(dict(mode=mode,hud=False,input_assist=False)))
                s=Settings(p)
                s.save()
                self.assertEqual(json.loads(p.read_text()),dict(mode=mode,hud=True))
                self.assertEqual(Settings(p).data,s.data)

    def test_no_controller_rpc(self):
        self.assertNotIn("kfg_input_assist",Control.VARS)
        self.assertFalse(hasattr(Control,"input_assist"))

    def test_upgrade(self):
        result=gate("kedavra-1.0.0-eclipse.1","kedavra-1.0.0",True,"boot",{})
        self.assertEqual(result["state"],"install")
        self.assertTrue(result["update"])
        self.assertFalse(result["replace"])

    def test_upgrade_and_reboot(self):
        new = "kedavra-3.0.0+direct"
        for old in ("kedavra-1.0.0", "kedavra-1.0.1", "kedavra-1.0.2", "kedavra-2.0.0-beta.1", "kedavra-2.0.0-beta.2", "kedavra-2.0.0-beta.3", "kedavra-2.0.0-beta.4", "kedavra-2.0.0", "kedavra-2.0.1-test.1", "kedavra-3.0.0", "kedavra-3.0.1-test.1", "kedavra-3.0.1-test.2", "kedavra-3.0.1-test.3", "kedavra-3.0.0-interp.1","kedavra-3.0.0-interp.2","kedavra-3.0.0-direct.1"):
            result = gate(old, new, True, "before", {})
            self.assertEqual(result["state"], "install")
            self.assertTrue(result["update"])
            self.assertFalse(result["replace"])
        record = {"version": new, "boot_id": "before"}
        self.assertEqual(gate(new, new, True, "before", record)["state"], "reboot")
        self.assertEqual(gate(new, new, True, "after", record)["state"], "ready")
        self.assertTrue(gate("kedavra-4.1.2-Lite", new, True, "before", {})["replace"])

    def test_counters_only(self):
        s=dict(pulse_turns=1,input_braked=1,input_retimed=0,input_source="virtual",
               motion_lock=2,motion_locks=7,projection_checks=9,projection_misses=3,
               pulse_lead_samples=41,motion_safety=2,beat_gaps=3,beat_repaints=1,beat_late_skips=8)
        self.assertEqual(Eclipse._engine_view(dict(s,axes=[0,0],buttons=123)),s)

    def test_missing_or_malformed_diagnostics_do_not_look_like_a_lock(self):
        self.assertEqual(Eclipse._engine_view({"motion_lock":4}), {"motion_lock":4})
        for value in (None, -1, 5, 1.0, False, "2", []):
            self.assertNotIn("motion_lock", Eclipse._engine_view({"motion_lock":value}))
        self.assertEqual(Eclipse._engine_view(dict(motion_locks=-1, projection_checks=True,
                         pulse_lead_samples=2**64, motion_safety="0", beat_gaps=-1,
                         beat_repaints="0", beat_late_skips=True, motion_lock=0)), {"motion_lock":0})
