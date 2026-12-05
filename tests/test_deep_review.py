"""Regression tests for telemetry boundaries and damaged on-disk state."""
import json
import tempfile
import unittest
from pathlib import Path
import helpers
from gfg_plugin.kedavra.hud import Rates
from gfg_plugin.game_book import GameBook
from gfg_plugin.settings import normalize, profile_key

def status(t, app=42, menu=False, count=0):
    return dict(time_ns=t, app_id=app, steam_ui=menu, refresh_ns=11111111,
                state="active", flips=count*3, sources=count, real=count, gen=count*2, repeat=0)

class DeepReviewTest(unittest.TestCase):
    def test_rates_do_not_mix_apps_or_steam_ui(self):
        r = Rates()
        self.assertIsNone(r.update(status(1e9, count=30)))
        self.assertEqual(r.update(status(2e9, count=60))["sources"], 30)
        self.assertIsNone(r.update(status(3e9, app=43, count=120)))
        self.assertEqual(r.update(status(4e9, app=43, count=150))["sources"], 30)
        self.assertIsNone(r.update(status(5e9, app=43, menu=True, count=240)))
        self.assertIsNone(r.update(status(6e9, app=43, count=270)))
        self.assertEqual(r.update(status(7e9, app=43, count=300))["sources"], 30)

    def test_fast_polling_accumulates_a_valid_interval(self):
        r = Rates()
        r.update(status(1e9, count=30))
        self.assertIsNone(r.update(status(1.1e9, count=33)))
        self.assertIsNone(r.update(status(1.1e9, count=33)))
        self.assertEqual(r.update(status(1.3e9, count=39))["sources"], 30)

    def test_damaged_game_book_is_safe_and_preserves_valid_samples(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"games.json"
            p.write_text(json.dumps({"games": {"app:42|90|hand": {
                "sessions": [None, "bad", {"real": 30}, {"real": 10**400}],
                "point": "invalid", "updated": "invalid"},
                "app:43|90|hand": {"sessions": None}}}))
            book = GameBook(p)
            a = book.profile(42,90,False)
            self.assertIsNone(a["point"])
            self.assertEqual(a["median_real"],30)
            self.assertEqual(book.profile(43,90,False)["sessions"],0)
            book.note_point(42,90,False,30,10,45)
            self.assertEqual(book.profile(42,90,False)["point"],30)

    def test_nonfinite_settings_do_not_stop_startup(self):
        self.assertIsNone(profile_key(float("inf")))
        cfg = normalize({"profiles":{"default":{"base_fps":float("inf")}}})
        self.assertEqual(cfg["profiles"]["default"]["base_fps"],45)

    def test_benchmark_save_is_atomic(self):
        from unittest.mock import patch
        from gfg_plugin.settings import Settings
        with tempfile.TemporaryDirectory() as d:
            cfg = Settings(Path(d)/"settings.json")
            with patch("gfg_plugin.settings.write_json_atomic", side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    cfg.save_benchmark("key",42,{"target":30,"tdp":10})
            self.assertNotIn("key",cfg.data["benchmarks"])
            self.assertNotIn("app:42",cfg.data["profiles"])
            cfg.save_benchmark("key",42,{"target":30,"tdp":10})
            self.assertIn("app:42",cfg.data["profiles"])

    def test_benchmark_context_tracks_sr_and_blade(self):
        from gfg_plugin.settings import Settings
        from gfg_plugin.benchmark_session import BenchmarkSession
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as d:
            cfg = Settings(Path(d)/"settings.json")
            b = BenchmarkSession(SimpleNamespace(settings=cfg))
            st = {"app_id":42,"transfer":"sdr"}
            _,p = cfg.profile_for(42)
            before = b.context(st,p,{},90,False)
            cfg.set_core("default","super_resolution",True)
            after = b.context(st,p,{},90,False)
            self.assertFalse(before["sr"])
            self.assertTrue(after["sr"])
            cfg.set_core("default","blade",True)
            self.assertTrue(b.context(st,p,{},90,False)["blade"])

    def test_missing_pace_is_not_a_healthy_fg_window(self):
        from gfg_plugin.governor import healthy
        samples = [dict(real=40, pace=None, pace_required=True)]*8
        self.assertIsNone(healthy(samples,40,True)["ok"])
        self.assertTrue(healthy([dict(real=40,pace=None)]*8,40,True)["ok"])
        self.assertFalse(healthy([dict(real=20,pace=None,pace_required=True)]*8,40,True)["ok"])
        self.assertTrue(healthy([dict(real=40,pace=1.,pace_required=True)]*8,40,True)["ok"])

    def test_inconclusive_trial_cannot_hold_ceiling_indefinitely(self):
        from gfg_plugin.pilot import PointPilot, TRIAL_TIMEOUT_S
        from helpers import Clock
        clock = Clock()
        p = PointPilot(clock=clock)
        p.trial_from, p.trial_cap = 30, 35
        p._go("trial","test",30)
        clock.t += TRIAL_TIMEOUT_S + 1
        result = p._trial(dict(at_ceiling=False),[30,35,40])
        self.assertEqual(p.phase,"locked")
        self.assertEqual(result["base_fps"],30)
        self.assertFalse(result["hold_ceiling"])

    def test_pilot_cannot_accept_trial_with_unknown_pace(self):
        from gfg_plugin.pilot import PointPilot
        from helpers import Clock
        clock = Clock()
        p = PointPilot(clock=clock)
        p.trial_from, p.trial_cap = 30,35
        p._go("trial","test",30)
        for _ in range(10):
            clock.t += 1
            result = p._trial(dict(game=True,confirmed=True,real=35,pace=None,
                                   pace_required=True,at_ceiling=True),[30,35,40])
        self.assertEqual(p.phase,"trial")
        self.assertEqual(p.promotions,0)

    def test_autopilot_rejects_invalid_sensor_data(self):
        from gfg_plugin.autopilot import Autopilot
        a = Autopilot()
        a.decide("auto",{"percent":float("inf")},float("inf"))
        self.assertFalse(a.hot)
        self.assertFalse(a.low_battery)
        a.decide("auto",{"percent":10},90)
        a.decide("auto",{"percent":"bad"},"bad")
        self.assertTrue(a.hot)
        self.assertTrue(a.low_battery)

    def test_fault_rates_follow_same_context_and_time_as_fps(self):
        r = Rates()
        r.update(dict(status(1e9,count=30),over_budget=100,ring_miss=20))
        v = r.update(dict(status(3e9,count=90),over_budget=104,ring_miss=22))
        self.assertEqual((v["over_budget"],v["ring_miss"]),(2.,1.))
        self.assertIsNone(r.update(dict(status(4e9,app=43,count=120),over_budget=150,ring_miss=70)))
        v = r.update(dict(status(5e9,app=43,count=150),over_budget=150,ring_miss=70))
        self.assertEqual((v["over_budget"],v["ring_miss"]),(0.,0.))
        self.assertIsNone(r.update(dict(status(20e9,app=43,count=600),over_budget=200,ring_miss=100)))
        v = r.update(dict(status(21e9,app=43,count=630),over_budget=200,ring_miss=100))
        self.assertEqual((v["over_budget"],v["ring_miss"]),(0.,0.))

    def test_incomplete_window_breaks_consecutive_failure_streak(self):
        from gfg_plugin.governor import PowerGovernor
        from helpers import Clock
        g=PowerGovernor(None,None,clock=Clock())
        g.tdp=10
        g.ceiling=15
        g.fail_streak=1
        g._decide(10,{"ok":None,"reason":"incomplete-pace"},None)
        self.assertEqual(g.fail_streak,0)
        self.assertEqual(g.tdp,10)

    def test_floor_backoff_saturates_even_for_large_failure_count(self):
        from gfg_plugin.governor import PowerGovernor
        from helpers import Clock
        c=Clock()
        g=PowerGovernor(None,None,clock=c)
        for mode, maximum in (("battery", 180), ("autopilot", 240), ("balanced", 300), ("quality", 1800)):
            with self.subTest(mode=mode):
                g.objective = mode
                g.floors[30]=(9,c()+10,1000000)
                g._failed(30,9)
                self.assertEqual(g.floors[30][1],c()+maximum)
                g.floors.clear()
                g._failed(30,9)
                self.assertEqual(g.floors[30][1],c()+{"battery":8,"autopilot":10,"balanced":15,"quality":300}[mode])
