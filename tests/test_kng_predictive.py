import unittest
from gfg_plugin.kng_controller_predictive import CycleMemory,PredictiveReserveController
class CycleTests(unittest.TestCase):
    def test_regular_cycle(self):
        c=CycleMemory()
        for t in range(85):
            heavy= t>=10 and (t-10)%20<4
            c.observe(t,10,9.8 if heavy else 7.,.85 if heavy else 1.,.85 if heavy else 1.,True)
        self.assertEqual(c.forecast(84),(90,10))
        self.assertIsNone(c.forecast(94))
    def test_irregular_cycle_rejected(self):
        c=CycleMemory()
        c.events.extend([(10,10),(25,10),(47,10),(80,10)])
        self.assertIsNone(c.forecast(100))
    def test_missing_and_actuation_not_onset(self):
        c=CycleMemory()
        for t in range(4):c.observe(t,10,7,1,1,True)
        c.observe(4,9,8.9,.8,.8,False)
        self.assertFalse(c.events)
        c.missing()
        self.assertEqual(c.clean,0)
    def test_expired_prediction_no_repeat(self):
        c=CycleMemory()
        c.events.extend([(10,10),(30,10),(50,10),(70,10)])
        c.misses=1
        self.assertIsNone(c.forecast(88))
    def test_thermal_priority(self):
        c=PredictiveReserveController(None)
        o=dict(tdp=12.,real=30.,pace=1.,draw=10.5,cap=30,cpu=40.,gpu=50.,
               temp=80.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
        self.assertEqual(c.decide(0,(1,30,3,"battery",False),o,hi=9.),(9.,"safety-limit"))
