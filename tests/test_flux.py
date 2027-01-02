"""Common state-machine contract of both editions. No hardware writes."""
import unittest
from helpers import Clock
from sandbox.vdeck import VPower, VGame
from sandbox.run import make_rig
from tools.flux_replay import virtual_kms
from gfg_plugin.governor import PowerGovernor
from gfg_plugin.flux import risk


class FluxTests(unittest.TestCase):
    def setUp(self):
        self.clock=Clock()
        self.power=VPower()
        self.gov=PowerGovernor(self.power, None, clock=self.clock)

    def tick(self,**changes):
        now=self.clock.t
        s=dict(flux=True, flux_valid=True, flux_ns=int(now*1e9), hz=90, delivered=90,
               key="app:22|90",cap=30,objective="battery",game=True,ac=False,epoch=1,
               temp_c=70.,pace=1.,real=30.,draw_w=min(10.,self.power.tdp),pace_required=True)
        s.update(changes)
        self.clock.t+=1
        return self.gov.tick(s)

    def probe(self,**kw):
        for _ in range(12):
            st=self.tick(**kw)
            if st["probing"]:
                self.assertEqual(st["implementation"],"flux")
                return st
        self.fail("no experiment started")

    def test_partial_native_band_under_confirmed_spare_power(self):
        for fps in (27.,28.,29.,30.):
            with self.subTest(fps=fps):
                for _ in range(45):
                    st=self.tick(real=fps)
                self.assertLess(st["tdp_w"],15)
                self.assertGreaterEqual(st["flux"]["accepted"],1)
                self.gov.stop("end")
                self.assertEqual(self.power.tdp,15)

    def test_guard_does_not_spend_steady_output(self):
        self.probe()
        for _ in range(7):
            self.tick(real=27.,pace=.91,delivered=82.)
        self.assertEqual(self.power.tdp,15)
        self.assertEqual(self.gov.flux.rejected,1)

    def test_no_probes_on_ambiguous_measurements(self):
        for event in (dict(flux_valid=False),dict(real=26),dict(pace=.79),dict(pace=None),
                      dict(temp_c=None),dict(draw_w=None),dict(draw_w=float("nan")),dict(menu=True),
                      dict(experiment=True),dict(hz=0),dict(delivered=68),dict(real=27,draw_w=15)):
            for _ in range(15):
                self.tick(**event)
            self.assertEqual(self.power.tdp,15,event)

    def test_faults_revert_before_next_probe(self):
        for event in (dict(ring_miss=1),dict(over_budget=1),dict(real=19.),dict(epoch=2),
                      dict(pace=.61),dict(menu=True),dict(flux_valid=False),dict(draw_w=None),
                      dict(experiment=True),dict(cut_repeat=1),dict(ac=True),dict(temp_c=None)):
            with self.subTest(event=event):
                self.probe()
                self.assertLess(self.power.tdp,15)
                self.assertFalse(self.tick(**event)["probing"])
                self.assertEqual(self.power.tdp,15)
                self.gov.stop("reset")

    def test_failed_rollback_retains_obligation(self):
        self.probe()
        write=self.power.set_tdp_w
        self.power.set_tdp_w=lambda w: dict(success=False,state=self.power.status())
        self.assertEqual(self.tick(real=10.)["flux"]["state"],"restore-pending")
        self.power.set_tdp_w=write
        self.assertFalse(self.tick()["probing"])
        self.assertEqual(self.power.tdp,15.)

    def test_no_double_counting_same_snapshot(self):
        ns=int(self.clock.t*1e9)
        for _ in range(16):
            self.tick(flux_ns=ns)
        self.assertEqual(self.power.writes,0)

    def test_heat_never_rolls_up_a_pending_probe(self):
        self.probe()
        trial=self.power.tdp
        self.tick(temp_c=88.)
        self.assertLess(self.power.tdp,trial)
        self.tick(temp_c=98.)
        self.assertEqual(self.power.tdp,4.)
        self.assertIsNone(self.gov.flux.trial)

    def test_external_slider_wins_even_during_trial(self):
        self.probe()
        self.power.steam_slider(7)
        for _ in range(6):
            self.tick(real=20.)
        self.gov.stop("exit")
        self.assertEqual(self.power.tdp,7.)

    def test_neural_risk_and_cap(self):
        self.assertGreater(risk([.1,.15,.6,0,1.3,1.]),risk([1.,1.,0,1.,.75,.67]))
        self.power.tdp=11.
        for _ in range(45):
            self.tick()
            self.assertLessEqual(self.power.tdp,11.)
        self.gov.stop("exit")
        self.assertEqual(self.power.tdp,11.)

    def test_service_engine_echo_selection_and_restoration(self):
        for hz in (60,90):
            rig=make_rig(VGame('test',55),objective='battery',split=False,gpu_clock=False,refresh=hz)
            virtual_kms(rig)
            try:
                for _ in range(50):
                    rig.engine.step()
                    rig.sensors.step()
                    snap=rig.service.tick()
                    rig.clock.t+=1
                self.assertEqual(snap['governor']['implementation'],'flux')
                self.assertEqual(snap['pilot']['point'],30)
                self.assertLess(rig.power.tdp,15)
            finally:
                rig.service.stop()
            self.assertEqual(rig.power.tdp,15)
