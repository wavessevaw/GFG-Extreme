"""Kedavra Relight stays off unless the profile asks for it, and it does not replace SR.8.1."""
import unittest

from py_modules.gfg_plugin import filters


class RelightFilterTest(unittest.TestCase):
    def test_default_off_and_presets_do_not_enable_it(self):
        self.assertFalse(filters.OFF["relight"])
        self.assertEqual(filters.to_post(filters.OFF), "")
        self.assertEqual(filters.to_post(filters.preset("vivid")), "vibrance,cas=0.35")
        self.assertNotIn("relight", filters.to_post(filters.preset("hdr")))

    def test_toggle_is_one_token_and_old_profiles_stay_off(self):
        cfg = filters.normalize({"relight": True, "effects": ["vibrance"]})
        self.assertEqual(filters.to_post(cfg), "vibrance,relight")
        self.assertIn("Kedavra Relight", filters.summary(cfg))
        self.assertTrue(filters.is_active({"relight": True}))
        legacy = filters.normalize({"effects": ["clarity"], "sharpen": "cas", "sharpness": 0.4})
        self.assertFalse(legacy["relight"])
        self.assertEqual(filters.to_post(legacy), "clarity,cas=0.4")

    def test_super_resolution_does_not_clear_or_force_relight(self):
        saved = filters.normalize({"relight": True, "sharpen": "dls", "sharpness": 0.35})
        forced = filters.for_sr(saved, True)
        self.assertTrue(forced["relight"])
        self.assertTrue(forced["focus"])
        self.assertEqual(filters.to_post(forced), "relight,detail=1")
        self.assertEqual(filters.to_post(filters.for_sr(saved, False)), "relight,dls=0.35:0.17")

    def test_look_presets_still_match_when_relight_is_on(self):
        vivid = filters.preset("vivid")
        vivid["relight"] = True
        self.assertEqual(filters.preset_of(vivid), "vivid")


if __name__ == "__main__":
    unittest.main()
