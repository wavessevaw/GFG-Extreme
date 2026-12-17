import sys
import types
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock

import helpers  # noqa: F401
sys.modules.setdefault("decky", types.SimpleNamespace(logger=Mock()))
from gfg_plugin.plugin import Plugin
from gfg_plugin.kedavra import hud


class PanelTests(unittest.IsolatedAsyncioTestCase):
    async def test_policy_is_scoped_and_explicit_false_survives(self):
        p = Plugin()
        p.settings = Mock(data={"engine": {"super_resolution": True}, "profiles": {
            "app:2": {"core": {"super_resolution": False, "blade": True}},
            "app:3": {"core": {"super_resolution": False}}, "app:4": {"core": {}}}})
        result = await p.get_sr_policy([1, 2, 4])
        self.assertEqual(result["settings"], {"engine": {"super_resolution": True},
                         "profiles": {"app:2": {"core": {"super_resolution": False}}}})

    async def test_no_worker_round_trip_on_hit(self):
        p = Plugin()
        p._host_at = p._gate_at = time.monotonic()
        p._host_cache = {"device": "deck", "coexist": {}}
        p._gate_cache = {"state": "ready"}
        p.state, p.migration_report = {}, {}
        p.settings = Mock(data={"profiles": {}})
        p.settings.profile_for.return_value = ("default", {})
        p.ctl, p._worker = Mock(), Mock()
        self.assertEqual((await p.get_state())["device"], "deck")
        p._worker.assert_not_called()


class HudTests(unittest.TestCase):
    def test_exact_caps(self):
        for s in hud.SCALES:
            for frac in [0., .01, .125, .33, .50, .88, .99, 1.]:
                args = (55.25, 53.75, 48*s, 3.5*s, frac, hud.ICE)
                cv = hud.Canvas.plain(110, 110)
                cv.ring(*args)
                self.assertEqual(hud._ring_tile(110, 110, *args), bytes(cv.px))

    def test_input_change_invalidates_identical_picture(self):
        with tempfile.TemporaryDirectory() as d:
            h = hud.Hud(Path(d) / "hud")
            data = {"engine": "running", "height": 800}
            for mode in [0, 1, 0]:
                self.assertTrue(h.tick(True, dict(data, hud_input_version=mode)))
                self.assertEqual(hud.HEADER.unpack_from(h.path.read_bytes())[-1], mode)
