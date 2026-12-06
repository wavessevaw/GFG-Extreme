"""Invariant checks for adaptive neural controller, without trained weights."""
import unittest
from gfg_plugin.neural_mpc import SessionAdaptation,BoundedVeto

class KNGAdaptiveTest(unittest.TestCase):
    def test_veto_expires(self):
        v=BoundedVeto()
        a={"no_gain":True}
        self.assertFalse(v.allow(0,a,True))
        self.assertFalse(v.allow(1,a,True))
        self.assertTrue(v.allow(2,a,True))
        self.assertTrue(v.allow(20,a,True))
        v.update(True)
        self.assertFalse(v.allow(21,a,True))

    def test_calibration_never_uses_changed_power(self):
        a=SessionAdaptation()
        obs=dict(real=30,pace=1.,draw=7.,cap=30)
        hold=dict(mean=[.90,.90,.40])
        a.update(0,9,obs,hold)
        a.update(1,10,obs,hold)
        a.update(2,10,obs,hold)
        a.update(3,10,obs,hold)
        self.assertEqual(a.count,0)
        a.update(4,10,obs,hold)
        self.assertEqual(a.count,1)

    def test_missing_telemetry_aborts_calibration(self):
        a=SessionAdaptation()
        obs=dict(real=30,pace=1.,draw=7.,cap=30)
        hold=dict(mean=[.90,.90,.40])
        a.update(0,9,obs,hold)
        a.update(1,9,{**obs,"draw":None},hold)
        self.assertIsNone(a.pending)
        self.assertEqual(a.count,0)
