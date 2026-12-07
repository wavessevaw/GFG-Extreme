import unittest
from gfg_plugin.kng_controller_energy import arm
class EnergyMatrixTests(unittest.TestCase):
    def obs(self,w=12.,real=30.,pace=1.,draw=6.):
        return dict(tdp=w,real=real,pace=pace,draw=draw,cap=30,cpu=40.,gpu=50.,
                    temp=60.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
    ctx=(1,30,3,"battery",False)
    def test_all_arms_respect_binding_emergency(self):
        for i in range(16):
            c=arm(i)(None);c.decide(0,self.ctx,self.obs())
            self.assertEqual(c.decide(1,self.ctx,self.obs(12,20,.7,11.9)),(14,"binding-recovery"))
    def test_all_arms_respect_thermal_limit(self):
        for i in range(16):
            c=arm(i)(None)
            self.assertEqual(c.decide(0,self.ctx,self.obs(),hi=9),(9,"safety-limit"))
    def test_wait_guard_is_bounded(self):
        c=arm(2)(None)
        for t in range(12):w,reason=c.decide(t,self.ctx,self.obs(10,20,.65,5))
        self.assertEqual(w,10)
        self.assertEqual(c.decide(12,self.ctx,self.obs(10,20,.65,5)),(11,"bounded-fallback"))
    def test_binding_release_uses_probe(self):
        c=arm(4)(None)
        c.decide(0,self.ctx,self.obs(10,20,.7,9.9))
        c.applied(0,10,12,"binding-recovery",self.obs(10,20,.7,9.9))
        for t in range(1,4):w,reason=c.decide(t,self.ctx,self.obs(12,30,1.,7))
        self.assertEqual((w,reason),(11,"binding-loan-release"))
        c.applied(3,12,11,reason,self.obs(12,30,1.,7))
        self.assertEqual(c.tx[0],"probe")
        self.assertEqual(c.decide(4,self.ctx,self.obs(11,20,.7,10.9)),(12,"probe-rollback"))
    def test_persistent_memory_extends_repeated_lease(self):
        c=arm(8)(None);s=c.state(self.obs())
        c.remember_failure(0,11,s,False)
        self.assertFalse(c.blocked(23,11,s))
        c.remember_failure(24,11,s,False)
        self.assertTrue(c.blocked(50,11,s))
        self.assertFalse(c.blocked(50,11,c.state(self.obs(draw=3))))
    def test_context_reset_clears_lease(self):
        c=arm(15)(None);c.decide(0,self.ctx,self.obs())
        c.remember_failure(0,11,c.state(self.obs()),False)
        c.decide(1,(2,30,3,"battery",False),self.obs())
        self.assertFalse(c.failure_history)
    def test_all_arms_rollback_missing_probe(self):
        for i in range(16):
            c=arm(i)(None)
            for t in range(4):w,reason=c.decide(t,self.ctx,self.obs())
            c.applied(3,12,w,reason,self.obs())
            self.assertEqual(c.decide(4,self.ctx,self.obs(w,real=None)),(12,"probe-no-data"))
