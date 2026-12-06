import unittest
from gfg_plugin.context_shadow import ContextShadow
from sandbox.context_replay import run


class ContextShadowTest(unittest.TestCase):
    def setUp(self):
        self.o=ContextShadow()

    def sample(self,t,sensor_at=None,frame=None,**kw):
        s=dict(game=True,cap=30,key="app:7|90",epoch=1,objective="battery",
               real=18,pace=.7,pace_required=True,draw_w=5.)
        s.update(kw)
        return self.o.observe(t,7,s,{},dict(cpu_top_core_pct=25,gpu_busy_pct=25),
                   t if sensor_at is None else sensor_at,t*10**9 if frame is None else frame,
                   confirmed=True,steam_ui=False,policy_matches=True,before_tdp=9.)

    def test_synthetic_matrix(self):
        self.assertEqual(len(run()),84)

    def test_cached_sensor_is_not_independent(self):
        self.sample(0,sensor_at=0)
        self.assertEqual(self.sample(1,sensor_at=0)["label"],"unexplained_deficit")
        self.assertEqual(self.sample(2,sensor_at=2)["label"],"stall_candidate")

    def test_repeated_frame_invalidates_evidence(self):
        self.sample(0)
        self.sample(1)
        self.assertEqual(self.sample(2,frame=10**9)["label"],"unknown")

    def test_policy_epoch_resets_evidence(self):
        self.sample(0)
        self.sample(1)
        self.assertEqual(self.sample(2,epoch=2)["label"],"unexplained_deficit")

    def test_telemetry_gap_clears_evidence(self):
        self.sample(0)
        self.sample(1)
        self.assertEqual(self.sample(8)["label"],"unknown")

    def test_missing_pace_is_unknown_when_required(self):
        self.assertEqual(self.sample(0,pace=None)["label"],"unknown")

    def test_only_unsolicited_raise_can_be_flagged(self):
        self.sample(0)
        self.sample(1)
        self.o.event("governor-tdp",dict(why="fast-severe:18/30",was=9,watts=11))
        self.o.event("governor-tdp",dict(why="fast-restore:18/30",was=9,watts=11))
        self.o.event("governor-tdp",dict(why="pilot-measures",was=9,watts=15))
        self.assertEqual([x["suggestion"] for x in self.o.drain()],
                         ["review_transient_raise","legacy","legacy"])

    def test_event_buffer_bounded(self):
        for i in range(100):
            self.o.event("governor-tdp",dict(why="test",watts=i))
        self.assertEqual(len(self.o.drain()),16)
