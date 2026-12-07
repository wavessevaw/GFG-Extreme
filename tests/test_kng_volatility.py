import unittest
from gfg_plugin.kng_controller_volatility import VolatilityController
from gfg_plugin.kng_effects import EffectEnsemble

class VolatilityTests(unittest.TestCase):
    def setUp(self):
        self.c=VolatilityController(None)
        self.ctx=(1,30,3,"battery",False)
    def obs(self,w=10.,real=30.,pace=1.,draw=6.):
        return dict(tdp=w,real=real,pace=pace,draw=draw,cap=30,cpu=40.,gpu=50.,
                    temp=60.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
    def test_false_reprieve_does_not_trigger_large_jump(self):
        for t in range(4):self.c.decide(t,self.ctx,self.obs(real=19.,pace=.65))
        for t in range(4,8):
            w,why=self.c.decide(t,self.ctx,self.obs(draw=5.))
            self.assertEqual(w,10.)
        released=False
        for t in range(8,40):
            w,why=self.c.decide(t,self.ctx,self.obs(draw=5.))
            if w<10:
                released=True;break
        self.assertTrue(released,"risk must not permanently block descent")
    def test_binding_emergency_preserved(self):
        self.c.decide(0,self.ctx,self.obs())
        self.c.volatility=1.
        self.assertEqual(self.c.decide(1,self.ctx,self.obs(real=19.,pace=.65,draw=9.9)),
                         (12.,"binding-recovery"))
    def test_missing_data_during_probe_rolls_back(self):
        self.c.decide(0,self.ctx,self.obs())
        self.c.applied(1,10,9,"headroom-release",self.obs())
        self.assertEqual(self.c.decide(2,self.ctx,self.obs(9,real=None)),(10,"probe-no-data"))
    def test_nonbinding_rollback_not_persistent_floor(self):
        self.c.decide(0,self.ctx,self.obs())
        self.c.applied(1,10,9,"headroom-release",self.obs())
        o=self.obs(9,real=20,pace=.7,draw=5.)
        target,why=self.c.decide(2,self.ctx,o)
        self.c.applied(2,9,target,why,o)
        self.assertIsNone(self.c.failed_floor)
        self.assertGreater(self.c.failure_pressure,.5)
    def test_binding_rollback_preserves_floor(self):
        self.c.decide(0,self.ctx,self.obs())
        self.c.applied(1,10,9,"headroom-release",self.obs())
        o=self.obs(9,real=20,pace=.7,draw=8.9)
        target,why=self.c.decide(2,self.ctx,o)
        self.c.applied(2,9,target,why,o)
        self.assertEqual(self.c.failed_floor[0],9.)
    def test_quality_limit(self):
        self.assertEqual(self.c.decide(0,(2,30,3,"quality",False),self.obs(),hi=11.),
                         (11.,"pilot-or-quality"))
    def test_model_uncertainty_is_paired(self):
        class Fake:
            def __init__(self,k):self.k=k
            def encode(self,h):return None
            def decode(self,state,a):return [self.k+a[1]*.03]*12
        m=EffectEnsemble([Fake(.7),Fake(.9),Fake(1.1)])
        a=[[0,-1/3,0,0],[0,0,0,0],[0,1/3,0,0],[0,2/3,0,0]]
        out=m.predict([],a)
        self.assertAlmostEqual(out[0]["effect_min"][0],-.01)
        self.assertAlmostEqual(out[0]["effect_max"][0],-.01)
        self.assertGreater(out[0]["spread"][0],.3)
