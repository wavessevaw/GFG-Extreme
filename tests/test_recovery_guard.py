"""Only new upward requests receive extra evidence; rollback and thermal paths stay legacy."""
import unittest
from helpers import Clock
from sandbox.vdeck import VPower
from gfg_plugin.governor import PowerGovernor


class RecoveryGuardTest(unittest.TestCase):
    def make(self, objective="battery", guard=True):
        self.clock=Clock()
        self.power=VPower(user_tdp=15,minimum=4)
        self.g=PowerGovernor(self.power,None,clock=self.clock,recovery_guard=guard)
        self.g._start("game",objective)
        self.g.cap=30
        self.g.epoch=1
        self.g._write(9,"known-good-test-point")
        self.g.fast=False
        self.g.window_start=self.clock()
        self.g.stable=True
        self.g.stable_cap=30
        self.g.stable_tdp=9
        self.g.search_at[30]=self.clock()+10000
        self.obj=objective

    def feed(self,n,real=30,pace=1.,draw=8.9,**kw):
        for _ in range(n):
            self.clock.t+=1
            self.power.draw=draw
            self.g.tick(dict(game=True,key="game",objective=self.obj,cap=30,epoch=1,
                             real=real,pace=pace,pace_required=True,temp_c=65,draw_w=draw,
                             over_budget=0.,ring_miss=0.)|kw)

    def test_two_second_loading_stall_does_not_spend_watts(self):
        for mode in ("battery","balanced"):
            with self.subTest(mode=mode):
                self.make(mode)
                self.feed(2)
                self.feed(2,real=20,pace=.8)
                self.assertEqual(self.power.tdp,9)
                self.feed(2)
                self.assertEqual(self.power.tdp,9)

    def test_sustained_severe_load_gets_power_at_third_bad_sample(self):
        for mode in ("battery","balanced"):
            with self.subTest(mode=mode):
                self.make(mode)
                self.feed(2)
                self.feed(2,real=20,pace=.8)
                self.assertEqual(self.power.tdp,9)
                self.feed(1,real=20,pace=.8)
                self.assertEqual(self.power.tdp,11)

    def test_intermittent_but_repeated_severe_deficit_gets_power(self):
        self.make()
        self.feed(1)
        self.feed(2,real=20,pace=.8)
        self.feed(1)
        self.assertEqual(self.power.tdp,9)
        self.feed(1,real=20,pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_legacy_opt_out(self):
        self.make(guard=False)
        self.feed(2)
        self.feed(2,real=20,pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_quality_keeps_fast_raise(self):
        self.make("quality")
        self.feed(2)
        self.feed(2,real=20,pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_probe_rollback_keeps_fast_raise(self):
        self.make()
        self.g.probe_from=11
        self.feed(2)
        self.feed(2,real=20,pace=.8)
        self.assertEqual(self.power.tdp,11)
        self.assertIsNone(self.g.probe_from)

    def test_autopilot_does_not_raise_after_current_sample_recovers(self):
        self.make("autopilot")
        self.feed(5,real=20,pace=.8,draw=5.)
        self.feed(1,real=30,pace=1.,draw=8.9)
        self.assertEqual(self.power.tdp,9)

    def test_thermal_protection_is_unchanged(self):
        self.make()
        self.feed(1,temp_c=98)
        self.assertEqual(self.power.tdp,4)
