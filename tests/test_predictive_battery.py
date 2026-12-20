"""Predictive Battery with the real Governor ownership/temperature paths."""
import os
import unittest
from unittest.mock import patch
from helpers import Clock
from sandbox.vdeck import VPower, VGame
from sandbox.run import make_rig, play
from gfg_plugin.governor import PowerGovernor
from gfg_plugin.kng_runtime import KNGBridge
from gfg_plugin.kng_predictive_battery import PredictiveBattery
from gfg_plugin.rates import Rates


class Battery(unittest.TestCase):
    def make(self, ceiling=15):
        self.power = VPower(user_tdp=ceiling, minimum=4)
        self.clock = Clock()
        self.bridge = KNGBridge(None)
        self.gov = PowerGovernor(self.power, None, clock=self.clock, kng=self.bridge,
                                 startup_guard=True, response_guard=True, recovery_guard=True)

    def advance(self, n=1, **overrides):
        rows = []
        for _ in range(n):
            self.clock.t += 1
            q = dict(game=True, key='a', objective='battery', cap=30, epoch=1, ac=False,
                     dock=False, temp_c=65, kng_fresh=True, kng_eligible=True, real=30,
                     kng_mult=3., pace=1., kng_refresh=90, kng_output_control=True,
                     kng_predictive_battery=True, kng_output=90., draw_w=7.)
            q.update(overrides)
            self.power.draw = q['draw_w'] or 0
            self.gov.tick(q)
            rows.append(self.power.tdp)
        return rows

    def test_previously_learned_nine_is_only_a_hint(self):
        self.make()
        rows = self.advance(150,kng_start_w=9)
        self.assertEqual(rows[:9],[15]*9)
        self.assertEqual(rows[9],14)
        self.assertEqual(min(rows),11)
        self.assertEqual(set(rows),{11,12,13,14,15})
        self.assertEqual(self.power.writes,4)
        self.assertIsNone(self.bridge.transaction())

    def test_heavy_game_keeps_reserve(self):
        self.make()
        self.assertEqual(min(self.advance(120,draw_w=14.1)),15)
        self.assertEqual(min(self.advance(120,draw_w=12.1)),13)
        self.assertIsNone(self.bridge.transaction())

    def test_spare_light_game_has_sixteen_clean_samples(self):
        self.make()
        rows=self.advance(140)
        self.assertEqual(rows[:15],[15]*15)
        self.assertEqual(rows[15],14)
        self.assertEqual(rows[-1],11)

    def test_native_crash_rolls_back_even_when_ninety_is_displayed(self):
        for fps in (20,22.5,24,25):
            self.make()
            self.advance(16)
            self.assertEqual(self.power.tdp,14)
            self.assertEqual(self.advance(real=fps),[15])
            self.assertEqual(self.bridge.last_reason,'probe-rollback')
            self.assertEqual(min(self.advance(44)),15)

    def test_recovery_with_confirmed_native_deficit(self):
        self.make()
        self.advance(110)
        self.assertEqual(self.advance(real=23,draw_w=11),[11])
        self.assertEqual(self.advance(real=23,draw_w=11),[12])
        self.assertEqual(self.advance(4,real=25,draw_w=12),[12,13,13,14])
        self.assertEqual(min(self.advance(36)),14)

    def test_single_hitch_after_acceptance(self):
        self.make()
        self.advance(100)
        self.assertEqual(self.advance(real=20,draw_w=11),[11])
        self.assertEqual(max(self.advance(8)),11)

    def test_display_recovery_needs_pressure(self):
        self.make()
        self.advance(100)
        self.assertEqual(max(self.advance(15,kng_output=72,draw_w=11)),11)
        self.assertEqual(self.advance(4,kng_output=72,kng_pressure=True,draw_w=11)[-1],12)

    def test_missing_and_pressure_cannot_authorize_savings(self):
        for override in (dict(kng_pressure=True),dict(kng_fresh=False),dict(kng_output=None),
                         dict(pace=.90),dict(pace=None),dict(kng_output=87,kng_output_upper=90),
                         dict(real=25),dict(over_budget=1),dict(ring_miss=1)):
            self.make()
            self.assertEqual(min(self.advance(60,**override)),15,override)
            self.assertIsNone(self.bridge.faulted_key)
        self.make()
        self.advance(16)
        self.assertEqual(self.advance(2,kng_fresh=False),[14,15])

    def test_dropped_draw_does_not_hide_a_power_bound_load(self):
        self.make()
        for _ in range(4):
            self.assertEqual(min(self.advance(31,draw_w=14.9)),15)
            self.assertEqual(self.advance(draw_w=None),[15])
        self.assertEqual(min(self.advance(30,draw_w=None)),15)
        self.assertEqual(self.advance(draw_w=None),[14])

    def test_context_switch_aborts_a_probe(self):
        self.make()
        self.advance(16)
        self.assertEqual(self.power.tdp,14)
        self.assertEqual(self.advance(epoch=2),[15])
        self.assertIsNone(self.bridge.transaction())
        self.assertEqual(min(self.advance(15,epoch=2)),15)

    def test_missing_thermal_sensor_does_not_apply_seven_watt_profile(self):
        for temp in (None, float('nan')):
            self.make()
            self.assertEqual(self.advance(40,temp_c=temp,start_w=7,real=22),[15]*40)
            self.assertEqual(self.advance(15,start_w=7),[15]*15)
            self.assertEqual(self.advance(start_w=7),[14])
            self.assertEqual(self.advance(4,temp_c=temp,real=25),[14]*4)
            self.assertIsNone(self.bridge.transaction())

    def test_hot_start_keeps_thermal_steps_without_profile_collapse(self):
        self.make()
        rows=self.advance(40,temp_c=88,start_w=7,draw_w=14,real=21)
        self.assertEqual(rows[0],15)
        self.assertLess(min(rows),15)
        self.assertTrue(all(0 <= a-b <= 1 for a,b in zip(rows,rows[1:])))
        self.assertEqual(self.advance(temp_c=97),[4])
        self.assertEqual(self.advance(10,temp_c=88),[4]*10)

    def test_hot_limit_and_steam_ownership(self):
        self.make(9)
        self.assertEqual(set(self.advance(100)),{9})
        self.assertEqual(max(self.advance(8,real=21,draw_w=9)),9)
        self.make()
        self.advance(16)
        self.assertLessEqual(max(self.advance(4,real=21,temp_c=81)),14)
        self.assertEqual(self.advance(temp_c=97),[4])
        self.make()
        self.advance(16)
        self.power.tdp=8
        self.advance(real=20)
        self.assertEqual(self.power.tdp,8)
        self.gov.stop('test')
        self.assertEqual(self.power.tdp,8)

    def test_actual_service_routes_and_restores(self):
        with patch.dict(os.environ,{'GFG_EXPERIMENTAL_KNG':'1','GFG_EXPERIMENTAL_HPCG':'0'}):
            for hz in (90,60):
                rig=make_rig(VGame('battery',85,noise=0),objective='battery',refresh=hz)
                orig=rig.engine.status
                rig.engine.status=lambda: dict(orig(),predictive=True)
                play(rig,150)
                bridge=rig.service.governor.kng
                self.assertIsInstance(bridge.controller,PredictiveBattery)
                self.assertIsNone(bridge.faulted_key)
                self.assertEqual(rig.service.governor.cap,30)
                self.assertGreaterEqual(rig.power.tdp,11)
                self.assertLess(rig.power.tdp,15)
                rig.service.stop()
                self.assertEqual(rig.power.tdp,15)

    def test_count_pressure_within_one_context(self):
        rates=Rates()
        base=dict(time_ns=1,app_id=1,predict_pressure=41,predict_project=12,predict_late=0,
                  flips=90,sources=30,real=30,gen=60,repeat=0)
        self.assertIsNone(rates.update(base))
        change=rates.update(dict(base,time_ns=10**9+1,predict_project=17))
        self.assertEqual(change['predict_pressure'],0)
        self.assertEqual(change['predict_project'],5)
        self.assertIsNone(rates.update(dict(base,time_ns=2*10**9+1,app_id=2)))
