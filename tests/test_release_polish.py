"""Fault injection for the Hotfix 11 maintenance candidate."""
import os
import unittest
from unittest.mock import patch
from sandbox.run import make_rig,play
from sandbox.vdeck import VGame
from gfg_plugin.rates import Rates
from gfg_plugin.game_book import GameBook
from gfg_plugin.kng_runtime import KNGBridge
from helpers import Clock
from pathlib import Path
from tempfile import TemporaryDirectory

class PolishTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{"GFG_EXPERIMENTAL_KNG":"1","GFG_EXPERIMENTAL_HPCG":"0"})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_bad_engine_status_restores_owned_limit(self):
        for field,value in (("app_id","bad"),("app_id",-1),("refresh_ns","bad"),("refresh_ns",float("nan")),("refresh_ns",-1),("refresh_ns",1e-300),("policy","bad"),("time_ns",float("inf")),("req_base_fps",None)):
            with self.subTest(field=field,value=value):
                r=make_rig(VGame("bad-status",85,noise=0),objective="battery")
                play(r,100)
                self.assertTrue(r.power.owned)
                self.assertLess(r.power.tdp,15.)
                st=r.engine.status()
                st[field]=value
                with patch.object(r.service.ctl,"status",return_value=st):
                    result=r.service.tick()
                self.assertFalse(result["game"])
                self.assertFalse(r.power.owned)
                self.assertEqual(r.power.tdp,15.)
                r.service.stop()

    def test_policy_epoch_counters_are_not_cross_attributed(self):
        r=Rates()
        def status(t,p,base):
            return dict(time_ns=t*10**9,app_id=42,steam_ui=False,refresh_ns=11111111,
                        state="active",policy=p,req_base_fps=base,req_multiplier=1,req_auto_floor=0,
                        flips=t*90,sources=t*30,real=t*30,gen=t*60,repeat=0)
        self.assertIsNone(r.update(status(1,1,30)))
        self.assertIsNotNone(r.update(status(2,1,30)))
        self.assertIsNone(r.update(status(3,2,35)))
        self.assertIsNotNone(r.update(status(4,2,35)))

    def test_failed_kng_session_can_relaunch_same_game(self):
        r=make_rig(VGame("relaunch",85,noise=0),objective="battery")
        play(r,80)
        bridge=r.service.governor.kng
        key=r.service.governor.key
        bridge.faulted_key=key
        r.service.governor.stop("test-fallback")
        play(r,20)
        self.assertEqual(bridge.faulted_key,key)
        self.assertFalse(bridge.active)
        r.engine.app_id=769
        play(r,15)
        self.assertIsNone(bridge.faulted_key)
        r.engine.app_id=r.game.app_id
        play(r,60)
        self.assertTrue(bridge.active)
        r.service.stop()

    def test_stable_book_survives_write_failure(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"book.json"
            g=GameBook(p)
            groups={(42,90,False,"battery",30):{100:30}}
            g.remember_stable_power(groups)
            original=p.read_bytes()
            with patch("gfg_plugin.game_book.write_json_atomic",side_effect=OSError("disk full")):
                g.remember_stable_power({(42,90,False,"battery",30):{120:30}})
            self.assertEqual(p.read_bytes(),original)
            self.assertEqual(GameBook(p).stable_start(42,90,False,"battery",30),10.)

    def test_median_waits_for_confirmed_good_frames(self):
        r=make_rig(VGame("warm-median",85,noise=0),objective="battery")
        r.service.book.remember_stable_power({(r.game.app_id,90,False,"battery",30):{100:30}})
        # First confirmed readings are slow. Once the scene settles,
        # the hint must remain available, not be consumed by poor FPS.
        until=r.clock()+8
        r.game.load=lambda t:.28 if t<until else 1.
        play(r,25)
        self.assertTrue(any(x.get("why")=="kng-output-warm-start" for x in r.log),r.log[-30:])
        r.service.stop()

    def test_suspend_resume_mode_switch_engine_restart_matrix(self):
        # Virtual Deck: 4 modes x 2 refresh rates x 3 load profiles.
        # Both safety and resumption must hold; no physical FPS claim.
        for hz in (60,90):
            for mode in ("battery","autopilot","balanced","quality"):
                for fps in (42,65,100):
                    with self.subTest(hz=hz,mode=mode,fps=fps):
                        r=make_rig(VGame("lifecycle",fps,noise=.015),objective=mode,refresh=hz)
                        def advance(n):
                            for _ in range(n):
                                r.engine.step()
                                r.sensors.step()
                                snap=r.service.tick()
                                self.assertTrue(r.power.minimum<=r.power.tdp<=15.)
                                r.clock.t+=1
                            return snap
                        advance(100)
                        before=r.power.tdp
                        r.clock.t+=300.
                        # A time gap is not a new successful observation.
                        r.engine.step()
                        r.sensors.step()
                        r.service.tick()
                        r.clock.t+=1
                        self.assertGreaterEqual(r.power.tdp,before-.05)
                        snap=advance(80)
                        self.assertEqual(snap["policy"]["state"],"confirmed")
                        r.engine.stale_until=r.clock()+8
                        advance(8)
                        self.assertEqual(r.power.tdp,15.)
                        self.assertFalse(r.power.owned)
                        snap=advance(100)
                        self.assertEqual(snap["policy"]["state"],"confirmed")
                        r.engine.restart()
                        snap=advance(100)
                        self.assertEqual(snap["policy"]["state"],"confirmed")
                        for newmode in ("battery","autopilot","balanced","quality","off",mode):
                            r.settings.set_mode(newmode)
                            snap=advance(70)
                            self.assertEqual(snap["mode"],newmode)
                            self.assertEqual(snap["policy"]["state"],"confirmed")
                            if newmode=="off":
                                self.assertFalse(r.power.owned)
                                self.assertEqual(r.power.tdp,15.)
                        r.service.stop()
                        self.assertFalse(r.power.owned)
                        self.assertEqual(r.power.tdp,15.)

    def test_manual_power_override_is_preserved(self):
        for mode in ("battery","autopilot"):
            r=make_rig(VGame("manual",85,noise=0),objective=mode)
            play(r,100)
            manual=9.5 if abs(r.power.tdp-9.5)>.1 else 10.5
            r.power.steam_slider(manual)
            play(r,30)
            self.assertEqual(r.power.tdp,manual)
            self.assertFalse(r.power.owned)
            r.service.stop()
            self.assertEqual(r.power.tdp,manual)
