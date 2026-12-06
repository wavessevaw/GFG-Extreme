import unittest
from gfg_plugin.kng_adaptive import RegimeMemory

class AdaptiveLeaseTest(unittest.TestCase):
    def setUp(self):
        self.m=RegimeMemory()
        self.obs=dict(real=30.,pace=1.,draw=6.,cap=30,cpu=40.,gpu=50.)
        self.ctx=(1,30,3,"battery",False)
        self.pred={"predictions":[{"mean":[.99]*12,"spread":[.01]*12} for _ in range(4)]}
    def test_raise_from_unverified_point_does_not_create_lease(self):
        self.m.on_raise(0,8.,10.,self.pred)
        self.assertIsNone(self.m.anchor)
    def test_verified_point_lease_and_failed_probe_latch(self):
        for t in range(6):self.m.observe(t,self.ctx,8.,self.obs,self.pred)
        self.m.on_raise(5,8.,10.,self.pred)
        self.assertEqual(self.m.anchor,8.)
        for t in range(6,12):self.m.observe(t,self.ctx,10.,self.obs,self.pred)
        self.assertTrue(self.m.can_release(11,10.,self.pred))
        self.m.mark_release(11)
        self.m.on_rollback()
        for t in range(12,30):self.m.observe(t,self.ctx,10.,self.obs,self.pred)
        self.assertFalse(self.m.can_release(29,10.,self.pred))
    def test_context_switch_clears_lease(self):
        for t in range(6):self.m.observe(t,self.ctx,8.,self.obs,self.pred)
        self.m.on_raise(5,8.,10.,self.pred)
        self.m.observe(6,(2,30,3,"battery",False),10.,self.obs,self.pred)
        self.assertIsNone(self.m.anchor)
        self.assertEqual(len(self.m.good),0)
    def test_missing_telemetry_removes_recent_evidence(self):
        for t in range(6):self.m.observe(t,self.ctx,8.,self.obs,self.pred)
        self.m.on_raise(5,8.,10.,self.pred)
        for t in range(6,12):self.m.observe(t,self.ctx,10.,self.obs,self.pred)
        self.m.observe(12,self.ctx,10.,{**self.obs,"draw":None},self.pred)
        self.assertFalse(self.m.can_release(12,10.,self.pred))
