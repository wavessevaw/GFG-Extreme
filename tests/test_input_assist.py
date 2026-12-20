"""Input Assist eligibility and persistence."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
import helpers
from gfg_plugin.settings import Settings
from gfg_plugin.eclipse import Eclipse
from gfg_plugin.kedavra.ctl import Control


class AssistTest(unittest.TestCase):
    def test_existing_settings_default_on_and_rollback(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"settings.json"
            s=Settings(path)
            s.set_mode("battery")
            s.set_hud(False)
            s.set_input_assist(False)
            s=Settings(path)
            self.assertEqual(s.data,{"mode":"battery","hud":False,"input_assist":False})
            with self.assertRaises(ValueError):
                s.set_input_assist(1)
            with patch("gfg_plugin.settings.write_json_atomic",side_effect=OSError):
                with self.assertRaises(OSError):
                    s.set_input_assist(True)
            self.assertIs(s.data["input_assist"],False)
            s.set_input_assist(True)
            self.assertEqual(Settings(path).data,{"mode":"battery","hud":False})

    def test_control_uses_separate_typed_channel(self):
        c=Control(Path("/tmp"),Path("/tmp"))
        with patch.object(c,"_ctl") as send:
            c.input_assist(False)
            send.assert_called_once_with("kfg_input_assist",0)
            with self.assertRaises(ValueError):
                c.input_assist("1")
            with self.assertRaises(ValueError):
                c.set_var("kfg_input_assist",1)

    def test_no_repeated_ipc_and_no_write_to_legacy_engine(self):
        service=Eclipse(Mock(data={}),Mock())
        write=service.ctl.input_assist=Mock()
        status={"predictive_version":6,"input_assist":True}
        service._sync_assist(status,1)
        service.settings.data["input_assist"]=False
        service._sync_assist({**status,"predictive_version":5},2)
        service._sync_assist({"predictive_version":6},3)
        write.assert_not_called()
        write.side_effect=RuntimeError("controller unavailable")
        service._sync_assist(status,4)
        service._sync_assist(status,5)
        write.assert_called_once_with(False)
        write.side_effect=None
        service._sync_assist(status,19)
        service._sync_assist({**status,"input_assist":False},20)
        service._sync_assist({**status,"input_assist":False},27)
        self.assertEqual(write.call_count,2)
        service.settings.data["input_assist"]=True
        service._sync_assist({**status,"input_assist":False},28)
        write.assert_called_with(True)

    def test_aggregate_diagnostics_only(self):
        s=dict(input_source="virtual",input_confidence=88,input_retimed=7,input_braked=1)
        self.assertEqual(Eclipse._engine_view(dict(s,axes=[0,0],buttons=123)),s)
