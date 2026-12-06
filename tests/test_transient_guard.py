"""Isolate unsolicited recovery from rollback of our own TDP probes."""
import unittest
from helpers import Clock
from sandbox.vdeck import VPower
from gfg_plugin.governor import PowerGovernor


class TransientGuardTest(unittest.TestCase):
    def make(self, objective="battery", guard=True):
        self.clock = Clock()
        self.power = VPower(user_tdp=15, minimum=4)
        self.g = PowerGovernor(self.power, None, clock=self.clock, transient_guard=guard)
        self.g._start("game", objective)
        self.g.cap = 30
        self.g.epoch = 1
        self.g._write(9, "known-good-test-point")
        self.g.fast = False
        self.g.window_start = self.clock()
        self.g.stable = True
        self.g.stable_cap = 30
        self.g.stable_tdp = 9
        self.g.search_at[30] = self.clock() + 10000
        self.obj = objective

    def feed(self, n, real=30, pace=1., draw=8.9, **kw):
        for _ in range(n):
            self.clock.t += 1
            if draw is not None:
                self.power.draw = draw
            self.g.tick(dict(game=True,key="game",objective=self.obj,cap=30,epoch=1,
                             real=real,pace=pace,pace_required=True,temp_c=65,
                             draw_w=draw,over_budget=0.,ring_miss=0.) | kw)

    def test_three_second_nonbinding_streaming_dip_does_not_raise(self):
        for objective in ("battery", "balanced", "autopilot"):
            with self.subTest(objective=objective):
                self.make(objective)
                self.feed(2)
                self.feed(3, real=20, pace=.8, draw=5.)
                self.assertEqual(self.power.tdp,9)
                self.feed(1)
                self.assertEqual(self.power.tdp,9)

    def test_binding_severe_deficit_keeps_fast_response(self):
        for objective in ("battery", "balanced"):
            with self.subTest(objective=objective):
                self.make(objective)
                self.feed(2)
                self.feed(1, real=20, pace=.8)
                self.assertEqual(self.power.tdp,9)
                self.feed(1, real=20, pace=.8)
                self.assertEqual(self.power.tdp,11)

    def test_autopilot_waits_six_severe_samples(self):
        self.make("autopilot")
        self.feed(1)
        self.feed(4, real=20, pace=.8)
        self.assertEqual(self.power.tdp,9)
        self.feed(1, real=20, pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_missing_draw_has_bounded_fallback(self):
        self.make()
        self.feed(5, real=20, pace=.8, draw=None)
        self.assertEqual(self.power.tdp,9)
        self.feed(1, real=20, pace=.8, draw=None)
        self.assertEqual(self.power.tdp,11)

    def test_no_fast_raise_when_measured_draw_is_not_binding(self):
        self.make()
        self.feed(6, real=20, pace=.8, draw=5.)
        self.assertEqual(self.power.tdp,9)

    def test_telemetry_gap_breaks_confirmation(self):
        self.make()
        self.feed(1, real=20, pace=.8)
        self.clock.t += 5
        self.feed(1, real=20, pace=.8)
        self.assertEqual(self.power.tdp,9)

    def test_recovered_window_does_not_spend_watts(self):
        self.make()
        self.feed(3, real=20, pace=.8, draw=5.)
        self.feed(1)
        self.g.fail_streak = 1
        self.g._decide(self.clock(), dict(ok=False, reason="below-cap",real=20),65)
        self.assertEqual(self.power.tdp,9)
        self.assertEqual(self.g.fail_streak,0)

    def test_probe_rollback_keeps_existing_fast_guard(self):
        self.make()
        self.g.probe_from=11
        self.feed(3, real=20, pace=.8)
        self.assertEqual(self.power.tdp,11)
        self.assertIsNone(self.g.probe_from)

    def test_quality_keeps_fast_recovery(self):
        self.make("quality")
        self.feed(3, real=20, pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_legacy_opt_out_keeps_fast_recovery(self):
        self.make(guard=False)
        self.feed(3, real=20, pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_sustained_mild_deficit_can_still_raise(self):
        self.make()
        self.feed(18, real=27, pace=.9, draw=8.9)
        self.assertGreater(self.power.tdp,9)

    def test_thermal_protection_remains_immediate(self):
        self.make()
        self.feed(1,temp_c=98)
        self.assertEqual(self.power.tdp,4)

    def test_recovery_on_last_sample_prevents_stale_median_raise(self):
        self.make()
        self.feed(1)
        self.feed(1, real=20, pace=.8, draw=5.)
        self.feed(1, real=20, pace=.8, draw=5.)
        self.feed(1, real=30, pace=1., draw=8.9)
        self.assertEqual(self.power.tdp,9)

    def test_two_real_binding_samples_after_nonbinding_drop_are_required(self):
        self.make()
        self.feed(2, real=20, pace=.8, draw=5.)
        self.feed(1, real=20, pace=.8, draw=8.9)
        self.assertEqual(self.power.tdp,9)
        self.feed(1, real=20, pace=.8, draw=8.9)
        self.assertEqual(self.power.tdp,11)

    def test_balanced_mild_deficit_uses_window_threshold(self):
        self.make("balanced")
        self.feed(18, real=28.5, pace=1., draw=8.9)
        self.assertGreater(self.power.tdp,9)

    def test_missing_current_fps_cannot_authorize_stale_window_raise(self):
        self.make()
        self.feed(1, real=None, pace=None)
        self.g.fail_streak=1
        self.g._decide(self.clock(), dict(ok=False, reason="below-cap",real=20),65)
        self.assertEqual(self.power.tdp,9)
