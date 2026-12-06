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
        self.assertEqual([x["suggestion"] for x in self.o.drain(now=1,observed_tdp=11)],
                         ["review_transient_raise","legacy","legacy"])

    def test_event_buffer_bounded(self):
        for i in range(100):
            self.o.event("governor-tdp",dict(why="test",watts=i))
        self.assertEqual(len(self.o.drain()),16)

    def test_requested_raise_that_did_not_change_observed_limit(self):
        self.sample(0)
        self.sample(1)
        self.o.event("governor-tdp",dict(why="fast-severe:18/30",was=9,watts=11))
        self.assertEqual(self.o.drain(now=1,observed_tdp=9)[0]["suggestion"],"legacy")
        self.assertIsNone(self.o.response)

    def test_recovery_of_power_draw_invalidates_old_stall_label(self):
        self.sample(0)
        self.sample(1)
        self.assertEqual(self.sample(2,sensor_at=1,draw_w=8.9)["label"],"unexplained_deficit")

    def test_observer_failure_cannot_interrupt_governor_write(self):
        from sandbox.run import make_rig
        from sandbox.vdeck import VGame
        rig=make_rig(VGame("shadow fault",60),objective="battery")
        svc=rig.service
        if svc.context_shadow is None:
            self.skipTest("shadow explicitly disabled")
        def fail(*a,**kw):
            raise RuntimeError("injected diagnostic failure")
        svc.context_shadow.event=fail
        svc.governor._start("test","battery")
        self.assertTrue(svc.governor._write(10,"test"))
        self.assertEqual(svc.governor.tdp,10)
        self.assertEqual(rig.power.tdp,10)
        self.assertIsNone(svc.context_shadow)
        svc.stop()

    def test_pre_context_cached_sensor_not_counted(self):
        self.sample(0)
        self.sample(1)
        self.assertEqual(self.sample(2,sensor_at=1,epoch=2)["independent_sensor_samples"],0)
        self.assertEqual(self.sample(3,sensor_at=3,epoch=2)["independent_sensor_samples"],1)

    def test_response_is_logged_even_without_new_governor_write(self):
        self.sample(0)
        self.sample(1)
        self.o.event("governor-tdp",dict(why="fast-severe:18/30",was=9,watts=11))
        self.o.drain(now=1,observed_tdp=11)
        for t in (2,3,4,5):
            self.o.observe(t,7,dict(game=True,cap=30,key="app:7|90",epoch=1,
                           objective="battery",real=23,pace=.85,pace_required=True,draw_w=9.),
                           {},dict(cpu_top_core_pct=85,gpu_busy_pct=25),t,t*10**9,
                           confirmed=True,steam_ui=False,policy_matches=True,before_tdp=11.)
        records=self.o.diagnostics(5)
        self.assertTrue(any(r["event"]=="raise-response" and r["raise_response"]=="improved" for r in records))
        self.assertEqual(self.o.response,None)

    def test_transition_logging_rate_bound(self):
        records=[]
        for t in range(60):
            self.sample(t,real=30 if t%2 else 18,pace=1 if t%2 else .7)
            records.extend(self.o.diagnostics(t))
        self.assertLessEqual(len(records),12)

    def test_invalid_engine_timestamp_does_not_rewind_high_watermark(self):
        self.sample(1)
        self.sample(2)
        self.assertEqual(self.sample(3,frame=10**9)["label"],"unknown")
        self.assertEqual(self.sample(4,frame=2*10**9)["label"],"unknown")
