import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import helpers
from gfg_plugin.settings import Settings, normalize
from gfg_plugin.game_book import GameBook
from gfg_plugin.benchmark_session import BenchmarkSession

class DualSRTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cfg = Settings(Path(tmp.name) / "settings.json")
        self.key = self.cfg.make_game_profile(42)

    def test_existing_settings_default_to_ultra(self):
        for enabled in (False, True):
            raw = normalize({"engine": {"super_resolution": enabled}})
            self.assertEqual(raw["engine"]["super_resolution"], enabled)
            self.assertFalse(raw["engine"]["sr_light"])

    def test_mutual_exclusion_and_independent_focus_blade(self):
        self.cfg.set_core(self.key, "sr_light", True)
        self.cfg.set_core(self.key, "focus", False)
        self.cfg.set_core(self.key, "blade", True)
        self.cfg.set_core(self.key, "sr_ultra", True)
        self.assertEqual(self.cfg.core_for(42), dict(super_resolution=True, sr_light=False, sr_focus=False, blade=True))
        self.cfg.set_core(self.key, "sr_light", False)
        self.assertTrue(self.cfg.core_for(42)["super_resolution"])
        self.cfg.set_core(self.key, "sr_light", True)
        self.assertTrue(self.cfg.core_for(42)["sr_light"])
        self.assertFalse(self.cfg.core_for(42)["sr_focus"])
        self.assertTrue(self.cfg.core_for(42)["blade"])
        loaded = Settings(self.cfg.path)
        self.assertEqual(loaded.core_for(42), self.cfg.core_for(42))
        self.assertFalse(loaded.core_for(99)["sr_light"])
        self.cfg.set_core(self.key, "sr_light", False)
        self.assertFalse(self.cfg.core_for(42)["super_resolution"])
        self.cfg.set_core(self.key, "sr_ultra", True)
        self.assertTrue(self.cfg.core_for(42)["sr_focus"])

    def test_selection_atomic(self):
        self.cfg.set_core(self.key, "sr_ultra", True)
        previous = self.cfg.core_for(42)
        with patch("gfg_plugin.settings.write_json_atomic", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.cfg.set_core(self.key, "sr_light", True)
        self.assertEqual(self.cfg.core_for(42), previous)

    def test_light_history_distinct(self):
        book = GameBook(None)
        book.note_point(42, 90, False, 30, 12, 45)
        book.note_point(42, 90, False, 45, 9, 45, "light")
        self.assertEqual(book.profile(42, 90, False)["point"], 30)
        self.assertEqual(book.profile(42, 90, False, "light")["point"], 45)

    def test_benchmark_model_context_and_acknowledgment(self):
        svc = type("ServiceStub", (), {"settings": self.cfg})()
        b = BenchmarkSession(svc)
        profile = self.cfg.profile_for(42)[1]
        st = dict(app_id=42, transfer="sdr", sr_dual_capable=True, sr_light=False, sr_model_active="ultra", sr_active=True)
        self.cfg.set_core(self.key, "sr_ultra", True)
        ultra = b.context(st, profile, {}, 90, False)
        self.assertTrue(ultra["sr_model_ready"])
        self.cfg.set_core(self.key, "sr_light", True)
        waiting = b.context(st, profile, {}, 90, False)
        self.assertFalse(waiting["sr_model_ready"])
        st["sr_light"] = True
        self.assertFalse(b.context(st, profile, {}, 90, False)["sr_model_ready"])
        st["sr_model_active"] = "none"
        st["sr_active"] = False
        self.assertFalse(b.context(st, profile, {}, 90, False)["sr_model_ready"])
        st["sr_model_active"] = "light"
        st["sr_active"] = True
        st["sr_gpu_over_budget"] = True
        light = b.context(st, profile, {}, 90, False)
        self.assertTrue(light["sr_model_ready"])
        self.assertNotEqual(light, ultra)
        self.assertNotEqual(light, waiting)
