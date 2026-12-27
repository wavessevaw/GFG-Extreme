# SPDX-License-Identifier: GPL-3.0-or-later
"""End-to-end counter windows and power decisions without a Deck."""
import json
import sys
import time
import types
import unittest
from unittest.mock import Mock
from helpers import Clock
sys.modules.setdefault("decky", types.SimpleNamespace(logger=Mock()))
from gfg_plugin.governor import PowerGovernor, healthy
from gfg_plugin.kedavra.hud import Rates, live_for
from gfg_plugin.plugin import Plugin
from gfg_plugin.settings import defaults


def snapshot(ticks, period=11111111, **kw):
    d = dict(time_ns=1_000_000_000 + ticks*period, refresh_ns=period,
             flip_ns=1_000_000_000 + ticks*period, state="active", app_id=7,
             flip_real=ticks//2, flip_gen=ticks-ticks//2, flip_unknown=0, flip_cut=0,
             flip_repeat=0, flip_uneven=0, flip_missed=0, flips=ticks,
             real=ticks//2, gen=ticks-ticks//2, sources=ticks//2, repeat=0, flip_ontime=ticks)
    return {**d, **kw}


class Display(unittest.TestCase):
    def measure(self, first, last):
        r = Rates()
        self.assertIsNone(r.update(first))
        return live_for(last, r.update(last))

    def test_jitter_in_reporting_is_not_late_display(self):
        for hz in (60, 90):
            period = round(1e9/hz)
            st = snapshot(hz, period, time_ns=2_008_000_000)
            d = self.measure(snapshot(0, period), st)
            self.assertEqual(d["pace"], 1.)
            self.assertAlmostEqual(d["fps"], hz, places=4)

    def test_disjoint_late_and_repeat(self):
        d = self.measure(snapshot(0), snapshot(90, flip_gen=44, flip_repeat=1,
                                                flip_uneven=1, flip_ontime=88))
        self.assertEqual(d["pace"], 88/90)
        self.assertAlmostEqual(d["fps"], 89, places=4)

    def test_no_fictional_pace_on_missing_data(self):
        for kw in [dict(flip_ns=1), dict(flip_ns=1_500_000_000), dict(flip_ontime=91),
                   dict(flip_unknown=1, flip_gen=44), dict(cap_fps=30), dict(flip_uneven=2),
                   dict(focus_active=True), dict(steam_ui=True), dict(policy=1)]:
            self.assertIsNone(self.measure(snapshot(0), snapshot(90, **kw))["pace"], kw)

    def test_long_gap_includes_missed_slots(self):
        d = self.measure(snapshot(0), snapshot(60, flip_ns=1_999_999_990, time_ns=2_000_000_000,
                                               flip_missed=30, flip_ontime=59, flip_uneven=1))
        self.assertAlmostEqual(d["pace"], 59/90)


class Power(unittest.TestCase):
    def setUp(self):
        self.g = PowerGovernor(None, None, clock=Clock())
        self.g.tdp, self.g.ceiling, self.g.cap = 9., 15., 30
        self.g.objective = "battery"
        self.g.probe_from = 10.
        self.g._restore_acquisition = Mock()
        self.g._limits = Mock(return_value={"low": 4.0})
        self.g._write = Mock(return_value=True)
        self.sample = {"real": 30, "pace": .93, "kms_active": True, "pace_required": True}

    def test_two_dips_cancel_only_the_pending_step(self):
        self.assertFalse(self.g._delivery_guard(100, self.sample))
        self.assertTrue(self.g._delivery_guard(101, self.sample))
        self.g._restore_acquisition.assert_called_once_with(10., "delivery-dip")
        self.g.probe_from = None
        self.assertFalse(self.g._delivery_guard(102, self.sample))
        self.assertFalse(self.g._delivery_guard(103, self.sample))

    def test_no_restore_for_a_cut_or_unverified_event(self):
        for extra in [dict(cut_repeat=1), dict(experiment=True), dict(pace=1.),
                      dict(kms_active=False), dict(pace=None), dict(temp_c=89)]:
            self.g.delivery_dip_at = 100
            self.assertFalse(self.g._delivery_guard(101, {**self.sample, **extra}))
        self.assertFalse(self.g._delivery_guard(102, self.sample))
        self.assertFalse(self.g._delivery_guard(105, self.sample))
        self.g._restore_acquisition.assert_not_called()

    def test_good_average_does_not_hide_weak_tail(self):
        self.g.probe_from = None
        for pace in [.93, None]:
            samples = [self.sample | {"pace": 1.}]*7 + [self.sample | {"pace": pace}]
            v = healthy(samples, 30, True, pace_min=.93)
            self.assertTrue(v["ok"])
            self.assertFalse(v["delivery_ready"])
            self.g._decide(110, v, 60.)
        self.g._write.assert_not_called()

    def test_binding_and_light_draw_bounds(self):
        v = healthy([self.sample | {"pace": 1.}]*8, 30, True, pace_min=.93)
        for draw, target in [(8.9,8.), (None,8.), (4.,7.)]:
            self.g.probe_from = None
            self.g._decide(100, dict(v, draw=draw), 64.)
            self.g._write.assert_called_with(target, "window-held")


class Panel(unittest.IsolatedAsyncioTestCase):
    async def test_only_active_and_default_travel_in_poll(self):
        p = Plugin()
        p._host_at = p._gate_at = time.monotonic()
        p._host_cache = {"device":"deck","coexist":{}}
        p._gate_cache = {"state":"ready"}
        p.state, p.migration_report = {"app": 42}, {}
        p.ctl = Mock()
        p.ctl._capture_info.return_value = {}
        d = defaults()
        d["profiles"].update({"app:"+str(i): dict(d["profiles"]["default"],name=str(i)) for i in range(500)})
        d["profiles"]["app:7"]["core"] = {"super_resolution":False}
        p.settings = Mock(data=d)
        small, full = await p.get_state(True), await p.get_state()
        self.assertEqual(set(small["settings"]["profiles"]), {"app:42","default"})
        self.assertEqual(small["profiles"]["active"], "app:42")
        self.assertEqual(full["settings"], d)
        self.assertFalse(full["settings"]["profiles"]["app:7"]["core"]["super_resolution"])
        self.assertLess(len(json.dumps(small)), len(json.dumps(full))//10)
