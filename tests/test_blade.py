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

    async def test_core_dispatches_immediately_for_both_edges(self):
        self.plugin._profiles = lambda: {"active": "default"}
        self.plugin.service = Mock()
        self.plugin.service.resolution.app = 0
        self.plugin.ctl.status.return_value = {"fresh": True, "blade_capable": True}
        for enabled in (True, False, True, False):
            result = await self.plugin.set_core("default", "blade", enabled)
            self.plugin.settings.set_core.assert_called_with("default", "blade", enabled)
            self.plugin.ctl.set_var.assert_called_with("kfg_blade", int(enabled))
            self.assertEqual(result["requested"], enabled)
        self.assertEqual(self.plugin.ctl.set_var.call_count, 4)
        self.plugin.service.resolution.stop.assert_not_called()

    async def test_core_error_reports_failure_preserves_preference(self):
        self.plugin._profiles = lambda: {"active": "default"}
        self.plugin.service = Mock()
        self.plugin.log = Mock()
        self.plugin.ctl.status.return_value = {"fresh": True, "blade_capable": True}
        self.plugin.ctl.set_var.side_effect = RuntimeError("native command rejected")
        with self.assertRaisesRegex(RuntimeError, "preference saved; command not acknowledged"):
            await self.plugin.set_core("default", "blade", True)
        self.plugin.settings.set_core.assert_called_once_with("default", "blade", True)
        self.plugin.log.record.assert_called_once()

    async def test_core_never_dispatches_blade_for_other_controls(self):
        self.plugin._profiles = lambda: {"active": "default"}
        self.plugin.service = Mock()
        self.plugin.service.resolution.app = 0
        for tech in ("super_resolution", "focus"):
            await self.plugin.set_core("default", tech, True)
        self.plugin.ctl.set_var.assert_not_called()

    async def test_core_profile_race_does_not_dispatch(self):
        self.plugin._profiles = lambda: {"active": "app:42"}
        with self.assertRaisesRegex(ValueError, "profile changed"):
            await self.plugin.set_core("default", "blade", True)
        self.plugin.settings.set_core.assert_not_called()
        self.plugin.ctl.set_var.assert_not_called()
