import unittest
from helpers import Clock
from gfg_plugin.settings import normalize, MODES
from gfg_plugin.kedavra.ctl import Control
from sandbox.run import make_rig, play
from sandbox.vdeck import VGame

class LiteTests(unittest.TestCase):
    def test_removed_settings_and_convars(self):
        self.assertEqual(normalize({"power":{"enabled":True,"split":True},"engine":{"boost":True,"super_resolution":True},"profiles":{"default":{"filters":{"focus":True}}}}),{"mode":"autopilot","hud":True})
        self.assertEqual(set(MODES),{"quality","balanced","battery","autopilot"})
        self.assertEqual(set(Control.VARS),{"kfg_multiplier","kfg_base_fps","kfg_auto_floor","kfg_policy"})

    def test_modes_and_generation_at_90_and_60(self):
        for hz in (60,90):
            for mode in MODES:
                with self.subTest(hz=hz,mode=mode):
                    r=make_rig(VGame("lite",80,noise=0),refresh=hz,objective=mode)
                    play(r,300)
                    self.assertEqual(r.service.snapshot["policy"]["state"],"confirmed")
                    self.assertGreaterEqual(r.engine.cap,hz/3)
                    self.assertLessEqual(r.power.tdp,15)
                    r.settings.set_mode("off")
                    play(r,20)
                    self.assertEqual(r.engine._int("kfg_multiplier"),0)
                    self.assertFalse(r.service.governor.owned)
                    self.assertEqual(r.power.tdp,15)
                    r.settings.set_mode(mode)
                    play(r,60)
                    self.assertGreater(r.engine.cap,0)
                    r.service.stop()
                    self.assertEqual(r.power.tdp,15)
                    self.assertEqual(r.engine._int("kfg_multiplier"),0)

    def test_stale_and_pro_engine_cannot_receive_commands(self):
        r=make_rig(VGame("lite",80,noise=0))
        play(r,100)
        r.engine.old_engine=True
        before=r.engine.sends
        r.engine.step()
        r.service.tick()
        self.assertEqual(r.engine.sends,before)
        self.assertFalse(r.service.snapshot["game"])
        self.assertFalse(r.service.governor.owned)
        self.assertEqual(r.power.tdp,15)
        r.engine.old_engine=False
        play(r,10)
        self.assertTrue(r.service.snapshot["game"])

    def test_idle_and_off_do_not_claim_power(self):
        r=make_rig(VGame("lite",80,noise=0),fg="off")
        play(r,100)
        self.assertFalse(r.service.governor.owned)
        self.assertEqual(r.power.tdp,15)
        self.assertEqual(r.engine._int("kfg_multiplier"),0)
        r.settings.set_mode("battery")
        r.engine.app_id=769
        play(r,20)
        self.assertFalse(r.service.governor.owned)
        self.assertEqual(r.engine._int("kfg_multiplier"),0)

    def test_mode_switches_and_restore(self):
        r=make_rig(VGame("lite",65,noise=0),objective="battery")
        play(r,300)
        for mode in ("balanced","quality","autopilot","battery","off"):
            r.settings.set_mode(mode)
            play(r,50)
            self.assertEqual(r.service.snapshot["mode"],mode)
            self.assertEqual(r.service.snapshot["policy"]["state"],"confirmed")
        self.assertEqual(r.power.tdp,15)
        self.assertEqual(r.engine._int("kfg_multiplier"),0)

    def test_unavailable_ticks_do_not_recreate_policy_or_rates(self):
        r=make_rig(VGame("lite",80,noise=0))
        play(r,100)
        r.engine.old_engine=True
        r.service.tick()
        coord,rates=r.service.coord,r.service.rates
        for _ in range(10):
            r.service.tick()
        self.assertIs(r.service.coord,coord)
        self.assertIs(r.service.rates,rates)
        self.assertFalse(r.service.governor.owned)
        r.engine.old_engine=False
        play(r,10)
        self.assertTrue(r.service.snapshot["game"])
