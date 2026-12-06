import unittest
from helpers import Clock
from sandbox.vdeck import VPower
from gfg_plugin.governor import PowerGovernor
from gfg_plugin.governor_predictive import choose_descent

def samples(draw=8.0, **extra):
    return [dict(real=30, pace=1.0, pace_required=True, temp_c=65, draw_w=draw,
                 over_budget=0, ring_miss=0, **extra) for _ in range(6)]

class PredictiveGovernorTest(unittest.TestCase):
    def test_strict_window_and_bounds(self):
        kw=dict(cap=30, objective="battery", current=15, floor=4, duration=6)
        self.assertEqual(choose_descent(samples(), **kw), 12)
        self.assertIsNone(choose_descent(samples(predictive_fresh=False), **kw))
        self.assertIsNone(choose_descent(samples(draw=float("nan")), **kw))
        self.assertIsNone(choose_descent(samples()[:3], **kw))
        w=samples(); w[0]["real"]=24
        self.assertIsNone(choose_descent(w, **kw))
        self.assertIsNone(choose_descent(samples(), **{**kw,"objective":"quality"}))
        self.assertEqual(choose_descent(samples(draw=14.8), **kw), 14)

    def test_low_level_constructor_preserves_legacy_api(self):
        self.assertFalse(PowerGovernor(None,None).experimental_hpcg)

    def test_active_probe_rolls_back_on_severe_and_epoch(self):
        for fault in ("severe", "epoch"):
            with self.subTest(fault=fault):
                clock=Clock(); p=VPower(user_tdp=15.0)
                g=PowerGovernor(p,None,clock=clock,experimental_hpcg=True)
                def tick(**kw):
                    clock.t+=1
                    p.draw=min(p.tdp,8)
                    return g.tick(dict(game=True,key="test",objective="autopilot",cap=30,epoch=1,
                        real=30,pace=1,pace_required=True,temp_c=65,draw_w=p.draw, **{}) | kw)
                for _ in range(20):
                    tick()
                    if g.probe_from is not None: break
                self.assertIsNotNone(g.probe_from)
                base=g.probe_from
                self.assertTrue(g.is_settling())
                self.assertLess(p.tdp,base)
                tick(**({"real":20,"pace":.7} if fault=="severe" else {"epoch":2}))
                self.assertEqual(p.tdp,base)
                self.assertIsNone(g.probe_from)
                g.stop()
                self.assertEqual(p.tdp,15)

    def test_incomplete_window_cannot_commit_active_probe(self):
        from unittest.mock import Mock
        g=PowerGovernor(None,None,experimental_hpcg=True)
        g.cap=30; g.tdp=9; g.ceiling=15; g.probe_from=10
        g._restore_acquisition=Mock()
        g._decide(20,{"ok":True,"real":30,"p5":30,"pace":1,"predictive_evidence":False},65)
        g._restore_acquisition.assert_called_once_with(10,"predictive-insufficient-evidence")

    def test_failed_rollback_retains_original_acquisition_journal(self):
        from unittest.mock import Mock
        clock=Clock(); p=VPower(user_tdp=15.0)
        g=PowerGovernor(p,None,clock=clock,experimental_hpcg=True)
        g._start("game","autopilot"); g.cap=30; g.epoch=1
        self.assertTrue(g._write(12,"test"))
        g.probe_from=15
        original=p.set_tdp_w
        p.set_tdp_w=Mock(return_value={"success":False,"state":p.status()})
        g._restore_acquisition(15,"predictive-fault")
        self.assertIsNotNone(g.acquisition_restore)
        self.assertEqual(p.tdp,12)
        p.set_tdp_w=original
        g._retry_acquisition_restore()
        self.assertIsNone(g.acquisition_restore)
        self.assertEqual(p.tdp,15)

    def test_sustained_binding_deficit_recovers_without_waiting_two_windows(self):
        clock=Clock(); p=VPower(user_tdp=15)
        g=PowerGovernor(p,None,clock=clock,experimental_hpcg=True)
        g._start("game","autopilot"); g.cap=30; g.epoch=1
        g._write(9,"test")
        clock.t+=5
        g.recent.extend([25,25,25])
        self.assertFalse(g._predictive_recover(clock(),{"draw_w":6},65))
        self.assertTrue(g._predictive_recover(clock(),{"draw_w":8.9},65))
        self.assertEqual(p.tdp,11)

    def test_service_default_legacy_and_explicit_predictive_opt_in(self):
        import os
        from unittest.mock import patch
        from sandbox.run import make_rig
        from sandbox.vdeck import VGame
        for env, expected in (({}, False), ({"GFG_EXPERIMENTAL_HPCG": "0"}, False),
                              ({"GFG_EXPERIMENTAL_HPCG": "1"}, True)):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                rig=make_rig(VGame("default-check",60),objective="autopilot")
                self.assertIs(rig.service.governor.experimental_hpcg, expected)
                rig.service.stop()
