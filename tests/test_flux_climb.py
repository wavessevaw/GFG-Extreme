"""Reproduce the 90 Hz Autopilot stall with the actual pilot and power service."""
import unittest
from helpers import Clock
from sandbox.vdeck import VGame
from sandbox.run import make_rig
from tools.flux_replay import virtual_kms
from gfg_plugin.pilot import PointPilot


class ClimbTests(unittest.TestCase):
    def rig(self, mode="autopilot", hz=90, battery=80., **kw):
        r=make_rig(VGame('flux',55,noise=.008,**kw), objective=mode,split=False,
                   gpu_clock=False,refresh=hz,battery=battery)
        virtual_kms(r)
        self.addCleanup(r.service.stop)
        return r

    def tick(self,r):
        r.engine.step()
        r.sensors.step()
        s=r.service.tick()
        r.clock.t+=1
        return s

    def test_return_from_heavy_scene(self):
        for seed in range(1,6):
            with self.subTest(seed=seed):
                r=self.rig(load=lambda t:31/55 if 1180<=t<1360 else 1.,seed=seed)
                steps=[]
                for _ in range(540):
                    step=self.tick(r)
                    steps.append((step["pilot"]["phase"],r.engine.cap))
                    self.assertLessEqual(r.power.tdp,15.)
                self.assertEqual(set(steps[210:360]),{("locked",30)})
                for point in (35,40,45):
                    self.assertIn(("locked",point),steps[360:460])
                self.assertEqual(steps[-1],("locked",45))

    def test_battery_low_charge_and_60_hz_never_borrow(self):
        for kw in [dict(mode="battery"),dict(hz=60),dict(battery=17.)]:
            r=self.rig(**kw)
            for _ in range(200):
                self.tick(r)
                self.assertIsNone(r.service.governor.flux.promotion)
                self.assertIn(r.engine.cap,(0,30))
            if "battery" in kw:
                r.sensors.battery=55.
                for _ in range(180):
                    self.tick(r)
                self.assertEqual(r.engine.cap,45)

    def test_trial_needs_strict_admission(self):
        clock=Clock()
        p=PointPilot(clock=clock)
        ctx=dict(fg="auto",objective="autopilot",autopilot=True,app=1,game=True,
                 refresh=90,confirmed=True,flux_auto=True,output_first=True,can_test=True,
                 real=28.8,output=86.4,output_upper=86.4,pace=.96,pace_required=True,
                 tdp_w=8.,ceiling_w=15.,draw_w=7.8,at_ceiling=False)
        for _ in range(65):
            clock.t+=1
            r=p.tick(ctx)
            if r["phase"]=="trial":
                break
        self.assertEqual(r["trial_cap"],35)
        # This is healthy enough to stay on an existing point, but falls
        # short of 34.5 real and 88 unique frames required to move to 35.
        ctx.update(real=34.,output=87.,output_upper=87.,pace=87./90)
        for _ in range(7):
            clock.t+=1
            r=p.tick(ctx)
        self.assertEqual((r["phase"],r["point"]),("locked",30))
        self.assertEqual(p.promotions,0)

    def test_temporary_grant_and_slider_ownership(self):
        for action in ('menu','slider','reject'):
            r=self.rig()
            for _ in range(90):
                self.tick(r)
                grant=r.service.governor.flux.promotion
                if grant:
                    break
            self.assertIsNotNone(grant)
            point,prior,_=grant
            self.assertGreater(r.power.tdp,prior)
            self.assertLessEqual(r.power.tdp,prior+3)
            if action=='menu':
                r.engine.steam_ui=True
            elif action=='slider':
                r.power.steam_slider(6)
            else:
                r.game.load=lambda t:.54
            for _ in range(12):
                self.tick(r)
                if r.service.governor.flux.promotion is None:
                    break
            self.assertIsNone(r.service.governor.flux.promotion)
            self.assertEqual(r.power.tdp,6 if action=='slider' else prior)
