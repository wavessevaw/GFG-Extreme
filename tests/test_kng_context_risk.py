import unittest
from gfg_plugin.kng_controller_context_risk import ContextRiskController
from gfg_plugin.kng_risk import RiskModel,SHAPES

class ContextTests(unittest.TestCase):
    def setUp(self):
        self.c=ContextRiskController(None)
        self.ctx=(1,30,3,"battery",False)
    def obs(self,w=12.,real=30.,pace=1.,draw=6.,cpu=40.,gpu=50.):
        return dict(tdp=w,real=real,pace=pace,draw=draw,cap=30,cpu=cpu,gpu=gpu,
                    temp=60.,age=10,launch=200,mult=3.,gap=1.,fault=0.)
    def test_state_match_and_expiry(self):
        s=self.c._state(self.obs())
        self.c.failed_contexts.append((30,11,s,1))
        self.assertTrue(self.c._blocked(10,s,11))
        self.assertFalse(self.c._blocked(10,self.c._state(self.obs(draw=3)),11))
        self.assertFalse(self.c._blocked(10,self.c._state(self.obs(cpu=None)),11))
        self.assertFalse(self.c._blocked(31,s,11))
    def test_failure_records_pre_action_context(self):
        for t in range(4):w,why=self.c.decide(t,self.ctx,self.obs())
        self.c.applied(3,12,w,why,self.obs())
        o=self.obs(w,20,.7,w-.1)
        new,why=self.c.decide(4,self.ctx,o)
        self.assertEqual(why,"probe-rollback")
        self.c.applied(4,w,new,why,o)
        self.assertEqual(len(self.c.failed_contexts),1)
        self.assertEqual(self.c.failed_contexts[0][2],self.c._state(self.obs()))
    def test_missing_data_does_not_create_failure(self):
        for t in range(4):w,why=self.c.decide(t,self.ctx,self.obs())
        self.c.applied(3,12,w,why,self.obs())
        o=self.obs(w,real=None)
        new,why=self.c.decide(4,self.ctx,o)
        self.c.applied(4,w,new,why,o)
        self.assertFalse(self.c.failed_contexts)
    def test_context_switch_clears_memory(self):
        self.c.decide(0,self.ctx,self.obs())
        self.c.failed_contexts.append((30,11,self.c._state(self.obs()),1))
        self.c.decide(1,(2,30,3,"battery",False),self.obs())
        self.assertFalse(self.c.failed_contexts)
    def test_binding_emergency(self):
        self.c.decide(0,self.ctx,self.obs())
        self.assertEqual(self.c.decide(1,self.ctx,self.obs(12,20,.7,11.9)),(14,"binding-recovery"))
    def test_hold_has_zero_effect(self):
        layers=[dict(w=[[0.]*n for _ in range(m)],b=[0.]*m) for n,m in SHAPES]
        m=RiskModel(layers)
        state=m.encode([[0.]*16 for _ in range(12)])
        self.assertEqual(m.decode(state,[.8,0,.5,1.]),[0.]*6)
        self.assertEqual(m.decode(state,[.8,-1/3,.5,1.])[-1],.5)
