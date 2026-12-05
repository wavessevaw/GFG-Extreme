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

    def test_old_model_preferences_migrate_to_single_sr(self):
        for enabled in (False, True):
            for light in (False, True):
                raw = normalize({"engine": {"super_resolution": enabled, "sr_light": light},
                                 "profiles": {"app:42": {"core": {"super_resolution": enabled, "sr_light": light}}}})
                self.assertEqual(raw["engine"]["super_resolution"], enabled)
                self.assertNotIn("sr_light", raw["engine"])
                self.assertNotIn("sr_light", raw["profiles"]["app:42"]["core"])

    def test_sr_toggle_and_independent_focus_blade(self):
        self.cfg.set_core(self.key, "super_resolution", True)
        self.cfg.set_core(self.key, "focus", False)
        self.cfg.set_core(self.key, "blade", True)
        self.assertEqual(self.cfg.core_for(42), dict(super_resolution=True, sr_focus=False, blade=True))
        self.cfg.set_core(self.key, "super_resolution", False)
        self.assertFalse(self.cfg.core_for(42)["super_resolution"])
        self.assertTrue(self.cfg.core_for(42)["blade"])
        loaded = Settings(self.cfg.path)
        self.assertEqual(loaded.core_for(42), self.cfg.core_for(42))
        loaded.set_core(self.key, "super_resolution", True)
        self.assertTrue(loaded.core_for(42)["sr_focus"])
        for tech in ("sr_light", "sr_ultra"):
            with self.assertRaises(ValueError):
                loaded.set_core(self.key, tech, True)

    def test_selection_atomic(self):
        self.cfg.set_core(self.key, "super_resolution", True)
        previous = self.cfg.core_for(42)
        with patch("gfg_plugin.settings.write_json_atomic", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.cfg.set_core(self.key, "super_resolution", False)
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
        self.cfg.set_core(self.key, "super_resolution", True)
        st = dict(app_id=42, transfer="sdr", sr_single_capable=True, sr_model_active="none", sr_active=False)
        self.assertFalse(b.context(st, profile, {}, 90, False)["sr_model_ready"])
        st.update(sr_model_active="ultra", sr_active=True)
        self.assertFalse(b.context(st, profile, {}, 90, False)["sr_model_ready"])
        st.update(sr_model_active="sep6", sr_gpu_over_budget=True)
        self.assertTrue(b.context(st, profile, {}, 90, False)["sr_model_ready"])
        self.cfg.set_core(self.key, "super_resolution", False)
        self.assertFalse(b.context(st, profile, {}, 90, False)["sr_model_ready"])
        st.update(sr_model_active="none", sr_active=False)
        self.assertTrue(b.context(st, profile, {}, 90, False)["sr_model_ready"])
