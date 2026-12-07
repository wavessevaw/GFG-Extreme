import unittest
from gfg_plugin.kng_controller_adaptive import AdaptiveController

class AdaptiveControllerTests(unittest.TestCase):
    def setUp(self):
        self.c=AdaptiveController(None)
        self.ctx=(1,30,3,"battery",False)
    def obs(self,w=10.,real=30.,pace=1.,draw=6.):
        return dict(tdp=w,real=real,pace=pace,draw=draw,cap=30,cpu=40.,gpu=50.,
                    temp=60.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
    def test_nonbinding_failed_raise_does_not_ratchet(self):
        o=self.obs(real=20,pace=.7,draw=5)
        for t in range(6):target,why=self.c.decide(t,self.ctx,o)
        self.assertEqual((target,why),(11.,"bounded-fallback"))
        self.c.applied(5,10,11,why,o)
        for t in range(6,12):
            self.assertEqual(self.c.decide(t,self.ctx,self.obs(11,20,.7,5))[0],11)
        self.assertGreater(self.c.ineffective,0)
    def test_binding_emergency_not_blocked(self):
        self.c.decide(0,self.ctx,self.obs())
        self.c.raise_cooldown=100
        self.assertEqual(self.c.decide(1,self.ctx,self.obs(real=19,pace=.7,draw=9.9)),(12.,"binding-recovery"))
    def test_pace_only_nonbinding(self):
        for t in range(20):
            self.assertEqual(self.c.decide(t,self.ctx,self.obs(pace=.7))[0],10)
    def test_floor_records_only_actual_bad_probe(self):
        self.c.decide(0,self.ctx,self.obs())
        self.c.applied(1,10,9,"headroom-release",self.obs())
        target,why=self.c.decide(2,self.ctx,self.obs(9,20,.7,8.9))
        self.assertEqual((target,why),(10,"probe-rollback"))
        self.c.applied(2,9,target,why,self.obs(9,20,.7,8.9))
        self.assertEqual(self.c.failed_floor[0],9)
        for t in range(3,15):
            self.assertEqual(self.c.decide(t,self.ctx,self.obs(draw=8.5))[0],10)
    def test_missing_data_does_not_create_floor(self):
        self.c.decide(0,self.ctx,self.obs())
        self.c.applied(1,10,9,"headroom-release",self.obs())
        o=self.obs(9,real=None)
        target,why=self.c.decide(2,self.ctx,o)
        self.c.applied(2,9,target,why,o)
        self.assertIsNone(self.c.failed_floor)
    def test_reserve_release_is_reversible(self):
        for t in range(4):target,why=self.c.decide(t,self.ctx,self.obs(w=14,draw=7))
        self.assertEqual((target,why),(12,"reserve-release"))
        self.c.applied(3,14,target,why,self.obs(w=14,draw=7))
        self.assertEqual(self.c.decide(4,self.ctx,self.obs(12,20,.7,11.9)),(14,"probe-rollback"))
    def test_context_clears_floor(self):
        self.c.decide(0,self.ctx,self.obs())
        self.c.failed_floor=(9,100,8.)
        self.c.decide(1,(2,30,3,"battery",False),self.obs())
        self.assertIsNone(self.c.failed_floor)
