import unittest
from helpers import Clock
from gfg_plugin.settings import normalize
from gfg_plugin.kedavra.ctl import Control
from gfg_plugin.kedavra.hud import ACCENT
from sandbox.run import make_rig, play
from sandbox.vdeck import VGame

class LiteTests(unittest.TestCase):
    def test_removed_settings_and_convars(self):
        d=normalize({"power":{"enabled":True,"split":True},"engine":{"boost":True,"super_resolution":True},"profiles":{"default":{"filters":{"focus":True}}}})
        self.assertEqual(set(d),{"schema","profiles","hud","autopilot","power","engine"})
        self.assertEqual(d["engine"],{"above_x3":False})
        self.assertEqual(d["power"],{"enabled":True})
        self.assertNotIn("filters",d["profiles"]["default"])
        self.assertEqual(set(Control.VARS),{"kfg_multiplier","kfg_base_fps","kfg_auto_floor","kfg_hud","kfg_policy"})
        self.assertEqual(ACCENT,(82,214,74))

    def test_modes_and_generation_at_90_and_60(self):
        for hz in (60,90):
            for mode in ("battery","balanced","quality","autopilot"):
                with self.subTest(hz=hz,mode=mode):
                    r=make_rig(VGame("lite",80,noise=0),refresh=hz,objective=mode)
                    play(r,300)
                    self.assertEqual(r.service.snapshot["policy"]["state"],"confirmed")
                    self.assertGreater(r.engine.cap,0)
                    self.assertLessEqual(r.power.tdp,15)
                    r.settings.update_profile("default",{"fg":"off"})
                    play(r,20)
                    self.assertEqual(r.engine._int("kfg_multiplier"),0)
                    r.service.stop()
                    self.assertEqual(r.power.tdp,15)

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
