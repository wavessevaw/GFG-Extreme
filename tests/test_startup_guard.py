"""Startup grace is limited to a real app launch, never a permanent recovery delay."""
import unittest
from helpers import Clock
from sandbox.vdeck import VPower
from gfg_plugin.governor import PowerGovernor


class StartupGuardTest(unittest.TestCase):
    def make(self, objective="battery", guard=True):
        self.clock=Clock()
        self.power=VPower(user_tdp=15,minimum=4)
        self.g=PowerGovernor(self.power,None,clock=self.clock,startup_guard=guard)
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
        self.launch=self.clock()

    def feed(self,n,real=30,pace=1.,draw=8.9,**kw):
        for _ in range(n):
            self.clock.t+=1
            if draw is not None:
                self.power.draw=draw
            self.g.tick(dict(game=True,key="game",objective=self.obj,cap=30,epoch=1,
                             real=real,pace=pace,pace_required=True,temp_c=65,draw_w=draw,
                             over_budget=0.,ring_miss=0.,launch_at=self.launch,launch_app=7,
                             startup_fresh=True)|kw)

    def test_loading_spike_does_not_raise(self):
        self.make()
        self.feed(2)
        self.feed(3,real=20,pace=.8)
        self.assertEqual(self.power.tdp,9)
        self.feed(2)
        self.assertEqual(self.power.tdp,9)

    def test_sustained_demand_escapes_startup(self):
        self.make()
        self.feed(5,real=20,pace=.8)
        self.assertEqual(self.power.tdp,9)
        self.feed(1,real=20,pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_ready_ends_grace_early(self):
        self.make()
        self.feed(12)
        self.assertTrue(self.g._launch_ready)
        self.assertFalse(self.g._startup_active)
        self.feed(3,real=20,pace=.8)
        self.assertGreater(self.power.tdp,9)

    def test_expiry_restores_original_fast_response(self):
        self.make()
        self.clock.t+=180
        self.feed(3,real=20,pace=.8)
        self.assertGreater(self.power.tdp,9)

    def test_probe_rollback_unchanged(self):
        self.make()
        self.g.probe_from=11
        self.feed(3,real=20,pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_quality_unchanged(self):
        self.make("quality")
        self.feed(3,real=20,pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_legacy_opt_out(self):
        self.make(guard=False)
        self.feed(3,real=20,pace=.8)
        self.assertEqual(self.power.tdp,11)

    def test_thermal_protection_unchanged(self):
        self.make()
        self.feed(1,temp_c=98)
        self.assertEqual(self.power.tdp,4)

    def test_epoch_change_not_new_launch(self):
        self.make()
        self.feed(12)
        self.assertTrue(self.g._launch_ready)
        self.feed(1,epoch=2)
        self.assertTrue(self.g._launch_ready)
        self.assertFalse(self.g._startup_active)

    def test_stale_samples_do_not_confirm_readiness(self):
        self.make()
        self.feed(15,startup_fresh=False)
        self.assertFalse(self.g._launch_ready)

    def test_missing_launch_timestamp_uses_legacy(self):
        self.make()
        self.feed(3,real=20,pace=.8,launch_at=None)
        self.assertEqual(self.power.tdp,11)

    def test_recovered_window_does_not_add_watts(self):
        self.make()
        self.feed(3,real=20,pace=.8)
        self.feed(2)
        self.g.fail_streak=1
        self.g._decide(self.clock(),dict(ok=False,reason="below-cap",real=20),65)
        self.assertEqual(self.power.tdp,9)

    def test_startup_ready_survives_governor_reset_for_same_app(self):
        self.make()
        self.feed(12)
        self.assertTrue(self.g._launch_ready)
        self.g._reset_session()
        self.g.cap=30
        self.g._startup_observe(self.clock()+1,dict(launch_at=self.launch,launch_app=7,real=30,pace=1.))
        self.assertFalse(self.g._startup_active)
