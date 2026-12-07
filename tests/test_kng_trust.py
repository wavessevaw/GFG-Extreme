import unittest
from gfg_plugin.kng_controller_trust import TrustRegionController,FractionalTrustController

class TrustTests(unittest.TestCase):
    def setUp(self):
        self.ctx=(1,30,3,"battery",False)
    def obs(self,w=12.,real=30.,pace=1.,draw=6.):
        return dict(tdp=w,real=real,pace=pace,draw=draw,cap=30,cpu=40.,gpu=50.,
                    temp=60.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
    def test_initial_release_is_bounded(self):
        c=TrustRegionController(None)
        for t in range(4):w,reason=c.decide(t,self.ctx,self.obs())
        self.assertEqual((w,reason),(11.,"trust-release"))
        c.applied(3,12,w,reason,self.obs())
        self.assertEqual(c.decide(4,self.ctx,self.obs(11,20,.7,10.9)),(12,"probe-rollback"))
    def test_observed_probe_records_local_response(self):
        c=TrustRegionController(None)
        for t in range(4):w,reason=c.decide(t,self.ctx,self.obs())
        c.applied(3,12,w,reason,self.obs())
        for t in range(4,9):c.decide(t,self.ctx,self.obs(11,30,1.,6))
        self.assertTrue(c.samples)
        self.assertTrue(c.samples[-1][5])
    def test_ineffective_loan_return_is_not_intercepted(self):
        c=TrustRegionController(None)
        pre=self.obs(10,20,.65,5)
        c.decide(0,self.ctx,pre)
        c.applied(0,10,11,"bounded-fallback",pre)
        for t in range(1,4):w,why=c.decide(t,self.ctx,self.obs(11,20,.65,5))
        self.assertEqual((w,why),(10,"ineffective-loan-release"))
    def test_binding_emergency_unchanged(self):
        c=TrustRegionController(None)
        c.decide(0,self.ctx,self.obs())
        self.assertEqual(c.decide(1,self.ctx,self.obs(12,20,.7,11.9)),(14.,"binding-recovery"))
    def test_missing_data_aborts_probe(self):
        c=TrustRegionController(None)
        for t in range(4):w,reason=c.decide(t,self.ctx,self.obs())
        c.applied(3,12,w,reason,self.obs())
        self.assertEqual(c.decide(4,self.ctx,self.obs(11,real=None)),(12,"probe-no-data"))
        self.assertIsNone(c.trial)
    def test_thermal_ceiling_overrides(self):
        c=TrustRegionController(None)
        self.assertEqual(c.decide(0,self.ctx,self.obs(),hi=9.),(9.,"safety-limit"))
    def test_fractional_arm_is_distinct(self):
        self.assertEqual(TrustRegionController.quantum,1.)
        self.assertEqual(FractionalTrustController.quantum,.5)
    def test_context_clears_observations(self):
        c=TrustRegionController(None)
        c.decide(0,self.ctx,self.obs())
        c.samples.append((0,11,6,1,.04,False,4))
        c.decide(1,(2,30,3,"battery",False),self.obs())
        self.assertFalse(c.samples)
