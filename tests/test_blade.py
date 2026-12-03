import asyncio
import unittest
from unittest.mock import Mock
import helpers
import sys, types
sys.modules.setdefault("decky", types.SimpleNamespace(logger=Mock()))
from gfg_plugin.plugin import Plugin


class BladeTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.plugin = Plugin()
        self.plugin.lock = asyncio.Lock()
        self.plugin.stopping = False
        self.plugin.ctl = Mock()
        self.plugin.settings = Mock()

        async def worker(call, *args):
            return call(*args)
        self.plugin._worker = worker

    async def test_switch_does_not_change_focus_or_sr(self):
        self.plugin.ctl.status.return_value = {"fresh": True, "blade_capable": True}
        for enabled in (True, False):
            await self.plugin.set_blade(enabled)
            self.plugin.settings.set_section.assert_called_with("engine", {"blade": enabled})
            self.plugin.ctl.set_var.assert_called_with("kfg_blade", int(enabled))
        self.assertEqual(self.plugin.ctl.set_var.call_count, 2)

    async def test_old_or_stale_runtime(self):
        for status in ({"fresh": True}, {"fresh": False, "blade_capable": True}):
            self.plugin.ctl.status.return_value = status
            with self.assertRaises(RuntimeError):
                await self.plugin.set_blade(True)
        self.plugin.ctl.set_var.assert_not_called()
