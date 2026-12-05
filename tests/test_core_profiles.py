import itertools
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import helpers
from gfg_plugin.settings import Settings
from gfg_plugin.filters import for_sr


class CoreProfileTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "settings.json"
        self.cfg = Settings(self.path)
        self.key = self.cfg.make_game_profile(42)

    def test_all_combinations_survive_reload_and_leave_other_game_independent(self):
        for sr, focus, blade in itertools.product((False, True), repeat=3):
            with self.subTest(sr=sr, focus=focus, blade=blade):
                for name, value in (("super_resolution",sr), ("focus",focus), ("blade",blade)):
                    self.cfg.set_core(self.key,name,value)
                loaded = Settings(self.path)
                core = loaded.core_for(42)
                profile = loaded.profile_for(42)[1]
                self.assertEqual(for_sr(profile["filters"], sr, core["sr_focus"])["focus"], focus)
                self.assertEqual((core["super_resolution"],core["blade"]), (sr,blade))
                self.assertFalse(loaded.core_for(99)["super_resolution"])
                self.assertFalse(loaded.core_for(99)["blade"])

    def test_inheritance_and_reactivation(self):
        self.cfg.set_core("default","super_resolution",True)
        self.assertTrue(self.cfg.core_for(42)["super_resolution"])
        self.cfg.set_core(self.key,"focus",False)
        self.cfg.set_core(self.key,"blade",True)
        self.cfg.set_core(self.key,"super_resolution",False)
        self.assertTrue(self.cfg.core_for(99)["sr_focus"])
        self.cfg.set_core(self.key,"super_resolution",True)
        self.assertTrue(self.cfg.core_for(42)["sr_focus"])
        self.cfg.drop_game_profile(42)
        self.assertFalse(self.cfg.core_for(42)["blade"])

    def test_failed_write_preserves_previous_selection(self):
        previous = self.cfg.rev
        with patch("gfg_plugin.settings.write_json_atomic", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                self.cfg.set_core(self.key,"blade",True)
        self.assertFalse(self.cfg.core_for(42)["blade"])
        self.assertEqual(self.cfg.rev,previous)

    def test_explicit_default_off_clears_old_per_app_sr_overrides_only(self):
        self.cfg.set_core(self.key, "super_resolution", True)
        self.cfg.set_core(self.key, "blade", True)
        self.cfg.set_core(self.key, "focus", False)
        self.cfg.set_core("default", "super_resolution", True)
        self.cfg.set_core("default", "super_resolution", False)
        loaded = Settings(self.path)
        self.assertFalse(loaded.core_for(42)["super_resolution"])
        self.assertFalse(loaded.core_for(99)["super_resolution"])
        self.assertTrue(loaded.core_for(42)["blade"])
        self.assertFalse(loaded.core_for(42)["sr_focus"])
        loaded.set_core("default", "super_resolution", True)
        self.assertTrue(loaded.core_for(99)["super_resolution"])

    def test_per_app_off_keeps_other_games_independent(self):
        self.cfg.set_core("default", "super_resolution", True)
        self.cfg.set_core(self.key, "super_resolution", False)
        self.assertFalse(self.cfg.core_for(42)["super_resolution"])
        self.assertTrue(self.cfg.core_for(99)["super_resolution"])

    def test_default_profile_cannot_shadow_global_blade_setting(self):
        raw = self.cfg.data
        raw["profiles"]["default"]["core"] = {"blade": False, "super_resolution": False}
        raw["engine"]["blade"] = True
        self.cfg.replace(raw)
        self.assertNotIn("core", self.cfg.data["profiles"]["default"])
        self.assertTrue(self.cfg.core_for(99)["blade"])
        key = self.cfg.make_game_profile(99)
        self.assertNotIn("core", self.cfg.data["profiles"][key])
        self.assertTrue(self.cfg.core_for(99)["blade"])
        self.cfg.set_core("default", "blade", False)
        self.assertFalse(self.cfg.core_for(99)["blade"])
