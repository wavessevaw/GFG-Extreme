"""Exercise the actual Decky entry point, with host-side paths redirected into a temp dir."""
import asyncio
import importlib
import json
import logging
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch
import helpers

class LiteStartupTest(unittest.IsolatedAsyncioTestCase):
    async def test_cold_start_and_legacy_settings(self):
        for raw, mode, hud in ((None,"autopilot",True),({"mode":"battery"},"battery",True),
                               ({"profiles":{"default":{"objective":"quality","fg":"auto"}},"hud":{"enabled":False}},"quality",False)):
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as td:
                root=Path(td)
                home=root/"home"
                home.mkdir()
                if raw is not None:
                    settings=home/".config/gfg-eclipse/settings.json"
                    settings.parent.mkdir(parents=True)
                    settings.write_text(json.dumps(raw))
                decky=types.SimpleNamespace(DECKY_USER_HOME=str(home),logger=logging.getLogger("lite-startup-test"))
                with patch.dict(sys.modules,{"decky":decky}):
                    backend=importlib.import_module("gfg_plugin.plugin")
                    entry=importlib.import_module("main")
                    self.assertIs(entry.Plugin,backend.Plugin)
                    installer,lease,hud_cls,coexist=backend.Installer,backend.ControllerLease,backend.Hud,backend.Coexistence
                    with patch.object(backend,"decky",decky), \
                         patch.object(backend,"Installer",side_effect=lambda *a,**k:installer(*a,**k,root=root,run=lambda *args,**kw:(1,""))), \
                         patch.object(backend,"ControllerLease",side_effect=lambda name:lease(name,root=root/"controller")), \
                         patch.object(backend,"Hud",side_effect=lambda:hud_cls(root/"hud.raw")), \
                         patch.object(backend,"Coexistence",side_effect=lambda *a,**k:coexist(*a,**k,var_root=root/"var")):
                        plugin=entry.Plugin()
                        await plugin._main()
                        try:
                            state=await plugin.get_state()
                            self.assertEqual(state["mode"],mode)
                            self.assertEqual(state["hud"],hud)
                            self.assertTrue(state["input_assist"])
                            self.assertTrue((await plugin.set_input_assist(False))["ok"])
                            self.assertFalse((await plugin.get_state(True))["input_assist"])
                            self.assertTrue((await plugin.set_input_assist(True))["ok"])
                            self.assertEqual(state["gate"]["state"],"install")
                            self.assertTrue((await plugin.set_hud(not hud))["ok"])
                            self.assertEqual((await plugin.get_state())["hud"],not hud)
                            self.assertFalse((await plugin.set_mode("balanced"))["ok"])
                            self.assertTrue((await plugin.set_mode("off"))["ok"])
                            self.assertEqual((await plugin.get_state())["mode"],"off")
                        finally:
                            await plugin._unload()

    async def test_cached_gate_poll_does_not_dispatch_worker(self):
        from unittest.mock import AsyncMock
        import time
        with patch.dict(sys.modules, {"decky": types.SimpleNamespace(logger=logging.getLogger("lite-cache-test"))}):
            Plugin=importlib.import_module("gfg_plugin.plugin").Plugin
        p=Plugin()
        p._gate_cache={"state":"ready"}
        p._gate_at=time.monotonic()
        p.settings=type("Settings",(),{"data":{"mode":"quality","hud":True}})()
        p.device="Steam Deck"
        p.state={}
        p._worker=AsyncMock(side_effect=AssertionError("cached gate used executor"))
        self.assertEqual((await p.get_state())["gate"],{"state":"ready"})
        p._worker.assert_not_called()

    async def test_health_worker_checks_later_trials(self):
        from unittest.mock import AsyncMock
        with patch.dict(sys.modules, {"decky": types.SimpleNamespace(logger=logging.getLogger("lite-health-test"))}):
            Plugin=importlib.import_module("gfg_plugin.plugin").Plugin
        p=Plugin()
        p.stopping=False
        p._owns_engine=lambda:True
        p.inst=types.SimpleNamespace(mark_healthy=lambda: True)
        p._installer_worker=AsyncMock(side_effect=[True, False, True])
        async def pause(_seconds):
            if p._installer_worker.await_count == 3:
                p.stopping=True
        with patch("gfg_plugin.plugin.asyncio.sleep", side_effect=pause):
            await p._health()
        self.assertEqual(p._installer_worker.await_count, 3)

    async def test_control_error_stops_generation_and_hud_error_is_isolated(self):
        from unittest.mock import Mock
        with patch.dict(sys.modules, {"decky": types.SimpleNamespace(logger=logging.getLogger("lite-fault-test"))}):
            backend=importlib.import_module("gfg_plugin.plugin")
        p=backend.Plugin()
        p._gate=lambda:{"state":"ready"}
        p.settings=types.SimpleNamespace(data={"hud":True})
        p.service=types.SimpleNamespace(tick=Mock(side_effect=RuntimeError("control fault")),
                                        stop=Mock())
        p.hud=types.SimpleNamespace(tick=Mock(),hide=Mock())
        with self.assertRaisesRegex(RuntimeError,"control fault"):
            p._control_tick()
        p.service.stop.assert_called_once_with()
        p.hud.hide.assert_called_once()
        p.service.stop.reset_mock()
        p.service.tick=Mock(return_value={"game":True})
        p.hud.tick.side_effect=RuntimeError("hud fault")
        with patch.object(backend,"decky",types.SimpleNamespace(logger=logging.getLogger("lite-fault-test"))):
            self.assertEqual(p._control_tick(),{"game":True})
        p.service.stop.assert_not_called()
