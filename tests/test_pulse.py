"""Eclipse 1.0 migration, display fields and read-only input."""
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

    def test_patch_upgrade_and_reboot(self):
        old, new = "kedavra-1.0.0", "kedavra-1.0.1"
        result = gate(old, new, True, "before", {})
        self.assertEqual(result["state"], "install")
        self.assertTrue(result["update"])
        self.assertFalse(result["replace"])
        record = {"version": new, "boot_id": "before"}
        self.assertEqual(gate(new, new, True, "before", record)["state"], "reboot")
        self.assertEqual(gate(new, new, True, "after", record)["state"], "ready")
        self.assertTrue(gate("kedavra-4.1.2-Lite", new, True, "before", {})["replace"])

    def test_counters_only(self):
        s=dict(pulse_turns=1,input_braked=1,input_retimed=0,input_source="virtual")
        self.assertEqual(Eclipse._engine_view(dict(s,axes=[0,0],buttons=123)),s)
