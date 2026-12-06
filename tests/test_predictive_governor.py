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

    def test_default_off(self):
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
