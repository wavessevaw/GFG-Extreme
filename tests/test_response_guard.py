"""Check response evidence and the separation between mandatory rollback and learning."""
import unittest
from unittest.mock import Mock
from helpers import Clock
from sandbox.vdeck import VPower
from gfg_plugin.governor import PowerGovernor

class ResponseGuardTest(unittest.TestCase):
    def make(self, enabled=True):
        self.clock=Clock()
        self.power=VPower(user_tdp=15,minimum=4)
        self.model=Mock()
        self.model.floor_failures.return_value={}
        self.g=PowerGovernor(self.power,self.model,clock=self.clock,response_guard=enabled)
        self.g._start("game","battery")
        self.g.cap=30
        self.g.epoch=1
        self.g._write(9,"known-good")
        self.g.fast=False

    def observe(self,n,real=20,pace=.8,draw=8.9,**kw):
        for _ in range(n):
            self.clock.t+=1
            self.g._response_observe(self.clock(),dict(real=real,pace=pace,draw_w=draw,
                        pace_required=True,response_fresh=True)|kw)

    def trial(self):
        self.observe(3)
        self.assertTrue(self.g._response_write_raise(self.clock(),11,"test-raise"))

    def test_no_response_and_headroom_defers_repeat_only(self):
        self.make()
        self.trial()
        self.observe(5,draw=7.)
        self.assertFalse(self.g._response_allow_raise(self.clock()))
        self.assertEqual(self.g.tdp,11)
        self.observe(7,draw=7.)
        self.assertTrue(self.g._response_allow_raise(self.clock()))

    def test_saturated_apu_never_delays_recovery(self):
        self.make()
        self.trial()
        self.observe(5,draw=10.9)
        self.assertTrue(self.g._response_allow_raise(self.clock()))

    def test_fps_gain_permits_repeat(self):
        self.make()
        self.trial()
        self.observe(5,real=23,draw=7.)
        self.assertTrue(self.g._response_allow_raise(self.clock()))

    def test_pace_gain_permits_repeat(self):
        self.make()
        self.trial()
        self.observe(5,pace=.86,draw=7.)
        self.assertTrue(self.g._response_allow_raise(self.clock()))

    def test_missing_draw_does_not_block_recovery(self):
        self.make()
        self.trial()
        self.observe(5,draw=None)
        self.assertTrue(self.g._response_allow_raise(self.clock()))

    def test_policy_change_discards_trial(self):
        self.make()
        self.trial()
        self.observe(5,draw=7.)
        self.g.epoch+=1
        self.observe(1,draw=7.)
        self.assertTrue(self.g._response_allow_raise(self.clock()))

    def test_stale_data_does_not_block_recovery(self):
        self.make()
        self.trial()
        self.observe(5,draw=7.)
        self.observe(1,draw=7.,response_fresh=False)
        self.assertTrue(self.g._response_allow_raise(self.clock()))

    def test_nonbinding_probe_rolls_back_without_persistent_floor(self):
        self.make()
        self.g.probe_from=11
        self.observe(2,draw=5.)
        self.g._restore_acquisition(11,"window-failed:below-cap")
        self.assertEqual(self.g.tdp,11)
        self.assertIsNone(self.g.probe_from)
        self.assertIn(30,self.g.floors)
        self.model.record_floor_failure.assert_not_called()
        self.assertEqual(self.g._floor(30),10)
        self.clock.t+=30
        self.assertEqual(self.g._floor(30),10)
        self.clock.t+=270
        self.assertEqual(self.g._floor(30),0)

    def test_binding_probe_keeps_persistent_floor(self):
        self.make()
        self.g.probe_from=11
        self.observe(2,draw=8.9)
        self.g._restore_acquisition(11,"window-failed:below-cap")
        self.assertEqual(self.g.tdp,11)
        self.assertIn(30,self.g.floors)
        self.model.record_floor_failure.assert_called_once()

    def test_unknown_probe_evidence_keeps_legacy_floor(self):
        self.make()
        self.g.probe_from=11
        self.observe(2,draw=None)
        self.g._restore_acquisition(11,"window-failed:below-cap")
        self.assertIn(30,self.g.floors)

    def test_opt_out_keeps_legacy_floor(self):
        self.make(enabled=False)
        self.g.probe_from=11
        self.observe(2,draw=5.)
        self.g._restore_acquisition(11,"window-failed:below-cap")
        self.assertIn(30,self.g.floors)

    def test_inconclusive_floor_preserves_stable_point_and_backoff(self):
        self.make()
        self.g.probe_from=11
        self.observe(2,draw=5.)
        self.g._restore_acquisition(11,"window-failed:below-cap")
        self.g.same_windows=6
        self.assertTrue(self.g._stable_check(10.9))
        self.assertEqual(self.g.stable_tdp,11)
        self.assertEqual(self.g.floors[30][2],1)
        self.g._write(9,"second-probe")
        self.g.probe_from=11
        self.observe(2,draw=5.)
        self.g._restore_acquisition(11,"window-failed:below-cap")
        self.assertEqual(self.g.floors[30][2],2)
        self.assertAlmostEqual(self.g.floors[30][1]-self.clock(),600)
        self.model.record_floor_failure.assert_not_called()
