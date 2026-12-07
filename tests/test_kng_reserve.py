import unittest
from gfg_plugin.kng_controller_reserve import ReserveController,ReserveResponseController

class ReserveTests(unittest.TestCase):
    def setUp(self):
        self.ctx=(1,30,3,"battery",False)
    def obs(self,w=12.,real=30.,pace=1.,draw=6.):
        return dict(tdp=w,real=real,pace=pace,draw=draw,cap=30,cpu=40.,gpu=50.,
                    temp=60.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
    def test_large_measured_headroom_releases_two_watts(self):
        c=ReserveController(None)
        for t in range(4):w,reason=c.decide(t,self.ctx,self.obs())
        self.assertEqual((w,reason),(10.,"adaptive-reserve-release"))
        c.applied(3,12,w,reason,self.obs())
        self.assertEqual(c.decide(4,self.ctx,self.obs(10,20,.7,9.9)),(12,"probe-rollback"))
    def test_high_risk_reserve_not_indefinite(self):
        c=ReserveController(None)
        c.decide(0,self.ctx,self.obs())
        c.volatility=.95
        c.failure_pressure=.8
        for t in range(1,8):
            w,why=c.decide(t,self.ctx,self.obs())
            if w<12:break
        self.assertLess(w,12)
        self.assertGreaterEqual(w,10)
    def test_floor_respected(self):
        c=ReserveController(None)
        c.decide(0,self.ctx,self.obs())
        c.failed_floor=(11,100,6.)
        for t in range(1,8):self.assertEqual(c.decide(t,self.ctx,self.obs())[0],12)
    def test_ineffective_raise_loan_and_return(self):
        c=ReserveResponseController(None)
        pre=self.obs(10,20,.65,5)
        c.decide(0,self.ctx,pre)
        c.applied(0,10,11,"bounded-fallback",pre)
        post=self.obs(11,20,.65,5)
        for t in range(1,4):w,why=c.decide(t,self.ctx,post)
        self.assertEqual((w,why),(10,"ineffective-loan-release"))
        c.applied(3,11,w,why,post)
        for t in range(4,7):
            self.assertEqual(c.decide(t,self.ctx,self.obs(10,20,.65,5))[0],10)
        self.assertEqual(c.counts["loan_return_accepted"],1)
    def test_undo_worsening_rolls_back(self):
        c=ReserveResponseController(None)
        pre=self.obs(10,20,.65,5)
        c.decide(0,self.ctx,pre)
        c.applied(0,10,11,"bounded-fallback",pre)
        post=self.obs(11,20,.65,5)
        for t in range(1,4):w,why=c.decide(t,self.ctx,post)
        c.applied(3,11,w,why,post)
        self.assertEqual(c.decide(4,self.ctx,self.obs(10,15,.5,9.9)),(11,"loan-undo-rollback"))
    def test_effective_raise_not_returned(self):
        c=ReserveResponseController(None)
        pre=self.obs(10,20,.65,5)
        c.decide(0,self.ctx,pre)
        c.applied(0,10,11,"bounded-fallback",pre)
        for t in range(1,4):
            w,why=c.decide(t,self.ctx,self.obs(11,24,.8,6))
            self.assertNotEqual(why,"ineffective-loan-release")
    def test_pilot_clears_loan(self):
        c=ReserveResponseController(None)
        pre=self.obs(10,20,.65,5)
        c.decide(0,self.ctx,pre)
        c.applied(0,10,11,"bounded-fallback",pre)
        self.assertEqual(c.decide(1,self.ctx,self.obs(11,20,.65,5),hi=14,hold_ceiling=True),(14,"pilot-or-quality"))
        self.assertIsNone(c.loan)
