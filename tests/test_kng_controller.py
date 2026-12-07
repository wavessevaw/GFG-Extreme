import unittest
from gfg_plugin.kng_controller import NeuralController

class IndependentTest(unittest.TestCase):
    def setUp(self):
        self.c=NeuralController(None)
        self.ctx=(1,30,3,"battery",False)
    def obs(self,w=10.,real=30.,pace=1.,draw=6.):
        return dict(tdp=w,real=real,pace=pace,draw=draw,cap=30,cpu=40.,gpu=50.,
                    temp=60.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
    def test_descent_without_model(self):
        for t in range(4):w,reason=self.c.decide(t,self.ctx,self.obs())
        self.assertEqual((w,reason),(9.,"headroom-release"))
        self.c.applied(3,10.,w,reason,self.obs())
        w,reason=self.c.decide(4,self.ctx,self.obs(9.,20.,.7,8.8))
        self.assertEqual((w,reason),(10.,"probe-rollback"))
    def test_bounded_deficit(self):
        for t in range(6):w,reason=self.c.decide(t,self.ctx,self.obs(real=20.,pace=.7,draw=5.))
        self.assertEqual((w,reason),(11.,"bounded-fallback"))
    def test_binding_emergency(self):
        w,reason=self.c.decide(0,self.ctx,self.obs(real=20.,pace=.7,draw=9.8))
        self.assertEqual((w,reason),(12.,"binding-recovery"))
    def test_missing_data_does_not_spend(self):
        self.assertEqual(self.c.decide(0,self.ctx,self.obs(real=None)),(10.,"missing-data"))
    def test_quality_respects_ceiling(self):
        self.assertEqual(self.c.decide(0,(2,30,3,"quality",False),self.obs(),hi=11.),(11.,"pilot-or-quality"))
    def test_thermal_limit_overrides(self):
        self.assertEqual(self.c.decide(0,self.ctx,self.obs(),hi=8.),(8.,"safety-limit"))
