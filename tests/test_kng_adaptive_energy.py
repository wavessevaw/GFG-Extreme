import unittest
from gfg_plugin.kng_controller_adaptive_energy import adaptive_arm
class AdaptiveEnergyTests(unittest.TestCase):
    ctx=(1,30,3,"battery",False)
    def obs(self,w=12.,real=30.,pace=1.,draw=6.):
        return dict(tdp=w,real=real,pace=pace,draw=draw,cap=30,cpu=40.,gpu=50.,
                    temp=60.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
    def test_all_arms_binding_and_thermal(self):
        for i in range(32):
            c=adaptive_arm(i)(None);c.decide(0,self.ctx,self.obs())
            self.assertEqual(c.decide(1,self.ctx,self.obs(12,20,.7,11.9)),(14,"binding-recovery"))
            self.assertEqual(c.decide(2,self.ctx,self.obs(),hi=9),(9,"safety-limit"))
    def test_fg_deficit_release_and_rollback(self):
        c=adaptive_arm(16)(None)
        for t in range(9):w,reason=c.decide(t,self.ctx,self.obs(12,30,.7,7))
        self.assertEqual((w,reason),(11,"deficit-release"))
        c.applied(8,12,11,reason,self.obs(12,30,.7,7))
        self.assertEqual(c.decide(9,self.ctx,self.obs(11,25,.6,10.5)),(12,"deficit-rollback"))
    def test_deficit_missing_rolls_back(self):
        c=adaptive_arm(16)(None)
        for t in range(9):w,reason=c.decide(t,self.ctx,self.obs(12,30,.7,7))
        c.applied(8,12,11,reason,self.obs(12,30,.7,7))
        self.assertEqual(c.decide(9,self.ctx,self.obs(11,real=None)),(12,"deficit-rollback"))
    def test_deficit_accepted(self):
        c=adaptive_arm(16)(None)
        for t in range(9):w,reason=c.decide(t,self.ctx,self.obs(12,30,.7,7))
        c.applied(8,12,11,reason,self.obs(12,30,.7,7))
        for t in range(9,14):w,reason=c.decide(t,self.ctx,self.obs(11,30,.7,7))
        self.assertEqual((w,reason),(11,"deficit-accepted"))
    def test_context_rehabilitation_requires_four_samples(self):
        c=adaptive_arm(8)(None);s=c.state(self.obs(draw=8))
        c.remember_failure(0,11,s,False)
        state=c.state(self.obs(draw=7.2))
        self.assertTrue(c.blocked(1,11,state))
        c.rows.extend([state]*4)
        self.assertFalse(c.blocked(5,11,state))
    def test_debt_release_is_bounded(self):
        c=adaptive_arm(4)(None)
        o=self.obs(10,20,.7,9.9)
        c.decide(0,self.ctx,o);c.applied(0,10,12,"binding-recovery",o)
        for t in range(1,5):w,reason=c.decide(t,self.ctx,self.obs(12,30,1.,7))
        self.assertEqual((w,reason),(11,"debt-release"))
        c.applied(4,12,11,reason,self.obs(12,30,1.,7))
        self.assertEqual(c.tx[0],"probe")
    def test_bad_nonbinding_alone_not_enough(self):
        c=adaptive_arm(16)(None)
        for t in range(6):w,reason=c.decide(t,self.ctx,self.obs(12,20,.7,6))
        self.assertNotEqual(reason,"deficit-release")
    def test_context_reset(self):
        c=adaptive_arm(31)(None);c.decide(0,self.ctx,self.obs())
        c.remember_failure(0,11,c.state(self.obs()),False)
        c.decide(1,(2,30,3,"battery",False),self.obs())
        self.assertFalse(c.failure_history)
