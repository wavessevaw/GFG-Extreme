import unittest
from gfg_plugin.kng_controller_compact import CompactController
class CompactTests(unittest.TestCase):
    def setUp(self):
        self.c=CompactController(None);self.ctx=(1,30,3,"battery",False)
    def obs(self,w=12.,real=30.,pace=1.,draw=6.):
        return dict(tdp=w,real=real,pace=pace,draw=draw,cap=30,cpu=40.,gpu=50.,
                    temp=60.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
    def start_probe(self):
        for t in range(4):w,why=self.c.decide(t,self.ctx,self.obs())
        self.assertEqual((w,why),(11.,"compact-release"))
        self.c.applied(3,12,w,why,self.obs())
    def test_rollback_and_memory(self):
        self.start_probe();o=self.obs(11,20,.7,10.9)
        self.assertEqual(self.c.decide(4,self.ctx,o),(12.,"probe-rollback"))
        self.c.applied(4,11,12,"probe-rollback",o)
        self.assertTrue(self.c.blocked(10,11,self.c.state(self.obs())))
    def test_missing_does_not_record_power_failure(self):
        self.start_probe();o=self.obs(11,real=None)
        self.assertEqual(self.c.decide(4,self.ctx,o),(12.,"probe-no-data"))
        self.c.applied(4,11,12,"probe-no-data",o)
        self.assertFalse(self.c.failures)
    def test_accepted_probe(self):
        self.start_probe()
        for t in range(4,9):self.c.decide(t,self.ctx,self.obs(11))
        self.assertEqual(self.c.counts["accepted"],1)
    def test_thermal_priority(self):
        self.start_probe()
        self.assertEqual(self.c.decide(4,self.ctx,self.obs(11),hi=8),(8,"safety-limit"))
    def test_ineffective_raise_loan(self):
        pre=self.obs(10,20,.65,5)
        self.c.decide(0,self.ctx,pre)
        self.c.applied(0,10,11,"bounded-fallback",pre)
        for t in range(1,4):w,why=self.c.decide(t,self.ctx,self.obs(11,20,.65,5))
        self.assertEqual((w,why),(10,"ineffective-loan-release"))
        self.c.applied(3,11,10,why,self.obs(11,20,.65,5))
        self.assertEqual(self.c.decide(4,self.ctx,self.obs(10,15,.5,9.9)),(11,"loan-undo-rollback"))
    def test_binding_emergency(self):
        self.c.decide(0,self.ctx,self.obs())
        self.assertEqual(self.c.decide(1,self.ctx,self.obs(12,20,.7,11.9)),(14,"binding-recovery"))
    def test_context_switch(self):
        self.start_probe()
        self.c.decide(4,(2,30,3,"battery",False),self.obs(11))
        self.assertIsNone(self.c.tx)
    def test_quality(self):
        self.assertEqual(self.c.decide(0,(2,30,3,"quality",False),self.obs(),hi=14),(14,"pilot-or-quality"))
