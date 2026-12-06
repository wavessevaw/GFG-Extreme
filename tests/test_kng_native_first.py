import unittest
from types import SimpleNamespace
from sandbox.kng_native_first import ReleaseScheduler
from sandbox.vdeck import VPower
from helpers import Clock
from gfg_plugin.governor import PowerGovernor

class Evidence:
    anchor=8.
    def can_release(self,*args):return True

class NativeFirstTest(unittest.TestCase):
    def setUp(self):
        self.clock=Clock()
        self.power=VPower(user_tdp=15,minimum=4)
        self.g=PowerGovernor(self.power,None,clock=self.clock)
        self.g._start("game","battery")
        self.g.cap=30
        self.g._write(11,"verified-point")
        self.g.stable=True
        self.g.stable_cap=30
        self.g.stable_tdp=11
        self.g.search_at[30]=self.clock()+30
        self.e=Evidence()
        self.a={"predictions":[{"mean":[.99]*12,"spread":[.01]*12} for _ in range(4)]}
        self.v=dict(ok=True,search_coverage=True,real=30,p5=30,pace=1.,over_budget=0,ring_miss=0)
    def advance(self,mode="strict"):
        return ReleaseScheduler(mode).advance(self.g,self.clock(),20,self.e,self.a,self.v,65)
    def test_native_first_does_not_write(self):
        self.assertTrue(self.advance())
        self.assertEqual(self.power.tdp,11)
        self.g._maybe_search(self.clock(),7.,self.v)
        self.assertTrue(self.g.search_probe)
        self.assertEqual(self.power.tdp,10)
        self.assertEqual(self.g.probe_from,11)
        self.g._finish_search(self.clock(),False)
        self.assertEqual(self.power.tdp,11)
        self.assertFalse(self.advance())
    def test_unstable_acquisition_is_never_interrupted(self):
        self.g.stable=False
        self.assertFalse(self.advance())
        self.assertEqual(self.power.tdp,11)
    def test_failed_probe_timer_preserved(self):
        self.g.search_failures[30]=1
        due=self.g.search_at[30]
        self.assertFalse(self.advance("rehab"))
        self.assertEqual(self.g.search_at[30],due)
    def test_due_native_search_untouched(self):
        self.g.search_at[30]=self.clock()
        self.assertFalse(self.advance())
    def test_external_owner_not_overwritten(self):
        self.power.steam_slider(13)
        self.assertFalse(self.advance())
        self.assertEqual(self.power.tdp,13)
    def test_old_floor_rehabilitation_does_not_erase_floor(self):
        self.g.floors[30]=(10.,self.clock()+100,1)
        self.assertFalse(self.advance())
        self.assertTrue(self.advance("rehab"))
        self.assertIn(30,self.g.floors)
    def test_recent_floor_is_not_rehabilitated(self):
        self.g.floors[30]=(10.,self.clock()+295,1)
        self.assertFalse(self.advance("rehab"))
    def test_quality_and_heat_are_excluded(self):
        self.g.objective="quality"
        self.assertFalse(self.advance())
        self.g.objective="battery"
        self.g.warm=True
        self.assertFalse(self.advance())
