"""Exercise the actual Eclipse policy protocol with a simulated status writer."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import helpers
from gfg_plugin.coexist import Coexistence
from gfg_plugin.eclipse import Eclipse, valid
from gfg_plugin.paths import CODENAME, VERSION
from gfg_plugin.rates import Rates, live_for
from gfg_plugin.lite_hud import Hud, items_for


class EclipseTests(unittest.TestCase):
    def test_direct_candidate_identity(self):
        root = Path(__file__).resolve().parents[1]
        package = json.loads((root / "package.json").read_text())
        lock = json.loads((root / "package-lock.json").read_text())
        manifest = json.loads((root / "plugin.json").read_text())
        self.assertEqual((VERSION, CODENAME), ("3.0.0-direct.1", "Direct"))
        self.assertEqual(package["version"], VERSION)
        self.assertEqual(lock["version"], VERSION)
        self.assertEqual(lock["packages"][""]["version"], VERSION)
        self.assertEqual(manifest["name"], "GFG Eclipse")
        self.assertIn(CODENAME, manifest["publish"]["description"])

    def setUp(self):
        self.st = dict(app_id=123, time_ns=10**9, policy=0, req_multiplier=0, req_auto_floor=0,
                       req_base_fps=0, lite_capable=True, predictive_version=13, fresh=True,
                       refresh_ns=11111111, state="active", pulse_turns=0, input_source="virtual",
                       input_confidence=81, steam_ui=False, predictive=False, interpolation_only=True,
                       flips=0, sources=0, real=0, gen=0, repeat=0, flip_real=0, flip_gen=0,
                       flip_repeat=0, flip_unknown=0, flip_missed=0, flip_uneven=0, flip_cut=0)
        self.writes = []
        self.now = 12.
        self.settings = SimpleNamespace(data={"mode":"autopilot"})
        self.ctl = SimpleNamespace(control_guard=lambda:"", input_assist=Mock(),
                                   controller_lease=SimpleNamespace(active=lambda:True),
                                   status=lambda:self.st.copy(), set_var=self.write)
        self.engine = Eclipse(self.settings, self.ctl, clock=lambda:self.now)

    def write(self, name, value):
        key = {"kfg_auto_floor":"req_auto_floor","kfg_base_fps":"req_base_fps",
               "kfg_multiplier":"req_multiplier","kfg_policy":"policy"}[name]
        self.writes.append((name,value))
        self.st[key] = value

    def step(self, **kw):
        self.now += 1
        self.st.update(kw)
        self.st["time_ns"] += 10**9
        return self.engine.tick()

    def test_vector_decisions_are_separate_from_presentations(self):
        names = ("vector_real", "vector_project", "vector_between", "vector_hold",
                 "vector_fallback", "vector_retimed", "vector_intent", "vector_miss")
        initial = dict.fromkeys(names, 100)
        self.step(**initial)
        self.step(**initial)
        # 25 new game frames, 65 synthetic requests, only 61 new synthetic flips.
        counts = dict(zip(names, (25, 20, 45, 0, 0, 5, 12, 4)))
        sample = {key: 100 + value for key, value in counts.items()}
        view = self.step(**sample, sources=25, flips=90, flip_real=25, flip_gen=61, flip_repeat=4)
        self.assertEqual({key: view["engine"][key] for key in names}, sample)
        self.assertEqual(view["live"]["vector_per_second"], counts)
        self.assertEqual(view["live"]["fps"], 86)
        self.assertEqual(view["live"]["real"], 25)
        self.assertAlmostEqual(view["live"]["pace"], 86/90)
        resumed = self.step(**initial)
        self.assertEqual(resumed["live"]["vector_per_second"], {"vector_hold": 0, "vector_fallback": 0})
        for bad in (None, -1, 2**64, True, 1., "1", []):
            view = self.step(**dict.fromkeys(names, bad))
            self.assertTrue(set(names).isdisjoint(view["engine"]))
            self.assertNotIn("vector_per_second", view["live"])

    def test_pace_tracks_presentations_instead_of_poll_jitter(self):
        def replay(**kw):
            rates = Rates()
            rates.update(dict(self.st, flip_ns=10**9, flip_ontime=0))
            snap = dict(self.st, time_ns=2007000000, flips=90, flip_real=45,
                        flip_gen=45, flip_ontime=90, flip_ns=1999999990)
            snap.update(kw)
            return live_for(snap, rates.update(snap))
        # A late poll is not a late presentation. FPS still uses elapsed time.
        self.assertEqual(replay()["pace"], 1.)
        self.assertLess(replay()["fps"], 90.)
        self.assertAlmostEqual(replay(flip_repeat=1, flip_gen=44, flip_ontime=89)["pace"],89/90)
        # One missed interval with a late arrival, plus one regular repeat.
        self.assertAlmostEqual(replay(flips=89, flip_repeat=1, flip_gen=43, flip_missed=1,
                                      flip_uneven=1, flip_ontime=87)["pace"],87/90)
        self.assertIsNone(replay(flip_unknown=1)["pace"])
        self.assertIsNone(replay(flip_ns=1600000000)["pace"])
        self.assertIsNone(replay(flip_ontime=91)["pace"])
        self.assertIsNone(replay(flip_gen=44, flip_repeat=1)["pace"])

    def test_x2_lcd_and_oled_panel_change(self):
        self.assertIn("controller", self.step(predictive_version=8))
        self.assertIn("controller", self.step(predictive_version=9))
        self.assertIn("controller", self.step(predictive_version=10))
        self.assertIn("controller", self.step(predictive_version=11))
        self.assertIn("controller", self.step(predictive_version=12))
        self.assertFalse(self.writes)
        self.step(predictive_version=13, refresh_ns=16666667)
        self.step()
        view=self.step(sources=30,flips=60,flip_real=30,flip_gen=30,predict_bridge=30,
                       predict_current_pair=8)
        self.assertEqual((self.st["req_multiplier"],self.st["req_base_fps"]),(2,0))
        self.assertEqual(view["refresh"],60)
        self.assertEqual(view["engine"]["predict_current_pair"],8)
        self.assertEqual((view["live"]["fps"],view["live"]["real"],view["live"]["pace"]),(60,30,1))
        sent = self.writes.copy()
        self.assertIsNone(self.step(refresh_ns=12500000,steam_ui=True)["live"]["fps"])
        self.step(steam_ui=False)
        view=self.step(sources=70,flips=140,flip_real=70,flip_gen=70)
        self.assertEqual((view["refresh"],view["live"]["fps"],view["live"]["real"]),(80,80,40))
        self.assertIsNone(self.step(refresh_ns=11111111,steam_ui=True)["live"]["fps"])
        self.step(steam_ui=False)
        view=self.step(sources=115,flips=230,flip_real=115,flip_gen=115)
        self.assertEqual((view["refresh"],view["live"]["fps"],view["live"]["real"]),(90,90,45))
        self.assertEqual(sent, self.writes)

    def test_pair_only_at_60_resets_hybrid_samples_and_counts_repeats(self):
        # A previous projection total is not an active projection. The
        # 59.94 Hz period must select the same policy as the 60 Hz one.
        self.step()
        self.step(predict_bridge=0, predict_settle=0, predict_project=1)
        hybrid = self.step(predict_project=2, flips=90, sources=45, flip_gen=45, flip_real=45)
        self.assertTrue(hybrid["live"]["extrapolating"])
        sent = self.writes.copy()
        for period in (16_683_333, 16_666_667):
            transition = self.step(refresh_ns=period, steam_ui=True)
            self.assertEqual(transition["refresh"], 60)
            self.assertNotIn("extrapolating", transition["live"])
            self.assertIsNone(transition["live"]["fps"])
            self.step(steam_ui=False, cap_fps=30, motion_lock=0)
            for real, bridges, settles, repeated in ((30,30,0,0), (20,20,20,0), (15,15,15,15)):
                def add(key, count):
                    return self.st[key] + count
                view = self.step(flips=add("flips",60), sources=add("sources",real),
                                 flip_real=add("flip_real",real), flip_gen=add("flip_gen",bridges+settles),
                                 flip_repeat=add("flip_repeat",repeated),
                                 predict_bridge=add("predict_bridge",bridges),
                                 predict_settle=add("predict_settle",settles))
                self.assertEqual(view["engine"]["cap_fps"], 30)
                self.assertEqual(view["engine"]["motion_lock"], 0)
                self.assertTrue(view["live"]["interpolating"])
                self.assertFalse(view["live"]["extrapolating"])
                self.assertEqual(view["live"]["fps"], 60-repeated)
                self.assertEqual(view["live"]["real"], real)
                self.assertAlmostEqual(view["live"]["pace"], (60-repeated)/60)
        # Corrections belong to the engine. A regression should remain
        # detectable in the status even at 60 Hz.
        self.assertTrue(self.step(predict_project=3)["live"]["extrapolating"])
        self.assertEqual(sent, self.writes)
        self.assertIsNone(self.step(refresh_ns=11_111_111)["live"]["fps"])
        self.assertTrue(self.step(predict_project=4)["live"]["extrapolating"])

    def test_ceiling_never_follows_telemetry_down(self):
        self.assertEqual(self.step()["policy"]["state"], "applying")
        self.assertEqual(self.step()["policy"]["state"], "confirmed")
        self.assertEqual(self.st["req_multiplier"], 2)
        self.assertEqual(self.st["req_base_fps"], 0)
        sent = self.writes.copy()
        for i in range(1,181):
            view = self.step(sources=i*21, flip_real=i*21, flip_gen=i*43, flip_repeat=i*26)
            self.assertEqual(view["live"]["fps"],64)
            self.assertEqual(view["live"]["real"],21)
            self.assertAlmostEqual(view["live"]["pace"],64/90,places=5)
        self.assertEqual(sent, self.writes)
        self.assertFalse(hasattr(self.engine,"governor"))
        self.ctl.input_assist.assert_not_called()
        self.assertEqual(len(items_for(view)),1)
        with tempfile.TemporaryDirectory() as d:
            hud=Hud(Path(d)/"hud")
            hud.tick(True,view)
            self.assertTrue(hud.path.stat().st_size>64)
            hud.hide()
            self.assertFalse(hud.path.exists())

    def test_pause_has_labeled_short_lived_reading_and_cannot_leak_across_games(self):
        self.step()
        self.step()
        self.step(sources=31, flip_real=31, flip_gen=57, flip_repeat=2, motion_lock=2, cap_fps=45)
        peek=self.step(steam_ui=True,input_source="off",motion_lock=0,pulse_turns=41,cap_fps=0)
        self.assertTrue(peek["live"]["paused"])
        self.assertEqual(peek["live"]["fps"],88)
        self.assertEqual(peek["engine"]["input_source"],"virtual")
        self.assertEqual(peek["engine"]["motion_lock"],2)
        self.assertEqual(peek["engine"]["cap_fps"],45)
        self.assertEqual(peek["engine"]["pulse_turns"],41)
        self.now+=6
        expired=self.step()
        self.assertIsNone(expired["live"]["fps"])
        self.assertEqual(expired["engine"]["motion_lock"],0)
        self.assertEqual(expired["engine"]["cap_fps"],0)
        self.assertIsNone(self.step(app_id=888,steam_ui=False)["live"]["real"])
        for _ in range(11):
            self.step(app_id=769)
        self.assertEqual(self.st["req_multiplier"],0)

    def test_switch_while_ack_pending_and_release(self):
        self.step()
        self.settings.data["mode"]="off"
        self.engine.stop()
        self.assertEqual(self.st["req_multiplier"],0)
        self.settings.data["mode"]="autopilot"
        self.step()
        self.assertEqual(self.st["req_multiplier"],2)
        self.engine.stop()
        self.assertEqual(self.st["req_multiplier"],0)
        sent=self.writes.copy()
        self.engine.stop()
        self.assertEqual(self.writes,sent)

    def test_require_pair_runtime_before_enabling(self):
        for key in ("interpolation_only", "predictive"):
            missing=dict(self.st)
            missing.pop(key)
            self.assertFalse(valid(missing))
            for bad in (not self.st[key],int(self.st[key]),None,"false"):
                self.assertFalse(valid({**self.st,key:bad}))

    def test_conflict_invalid_or_old_engine_never_writes(self):
        for key,value in (("app_id",True),("time_ns",None),("policy","0"),("predictive_version",5),
                         ("predictive_version",13.0),("pulse_turns",True),("pulse_turns",-1)):
            self.assertFalse(valid({**self.st,key:value}))
        self.step(fresh=False)
        self.step(fresh=True,predictive_version=5)
        self.ctl.controller_lease.active=lambda:False
        self.step(predictive_version=13)
        self.assertEqual(self.writes,[])
        self.ctl.input_assist.assert_not_called()

    def test_optional_continuum(self):
        v=Eclipse._engine_view({"continuum_slots":9, "continuum_edges":2,
                                "continuum_budget_skips":False})
        self.assertEqual(v, {"continuum_slots":9, "continuum_edges":2})
        self.assertEqual(Eclipse._engine_view({"continuum_slots":-1}),{})

    def test_path_indicators_are_deltas_and_do_not_inflate_fps(self):
        self.step()
        self.step(predict_bridge=15, predict_project=10, predict_settle=5)
        v=self.step(predict_bridge=55, flip_real=39, flip_gen=20, flip_repeat=31, pulse_turns=3)
        self.assertTrue(v["live"]["interpolating"])
        self.assertFalse(v["live"]["extrapolating"])
        self.assertEqual(v["live"]["fps"],59)
        v=self.step(predict_project=19,flip_repeat=121)
        self.assertTrue(v["live"]["extrapolating"])
        self.assertFalse(v["live"]["interpolating"])
        self.assertEqual(v["live"]["fps"],0)
        peek=self.step(steam_ui=True,input_source="off")
        self.assertTrue(peek["live"]["extrapolating"])
        self.assertNotIn("extrapolating",self.step(app_id=999,steam_ui=False)["live"])
        self.assertIn("controller", self.step(predictive_version=6))

    def test_shared_runtime_exclusion(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"homebrew/plugins/other/plugin.json"
            path.parent.mkdir(parents=True)
            manager=Coexistence(Path(d),version=VERSION)
            for name in ("GFG Extreme Lite","GFG Extreme","GFG Extreme Pro","GSF Kedavra"):
                path.write_text(json.dumps({"name":name}))
                self.assertIn(name,manager.control_error())
            path.write_text(json.dumps({"name":"GFG Eclipse"}))
            self.assertFalse(manager.control_error())
