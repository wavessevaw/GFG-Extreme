# SPDX-License-Identifier: GPL-3.0-or-later
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "py_modules"))
from gfg_plugin.kedavra import hud as kedavra_hud  # noqa: E402


def status(t, flips, sources, real, gen, repeat, **kw):
    st = {"engine": "running", "state": "active", "refresh_ns": 11111111, "multiplier": 3,
          "auto": True, "height": 800, "time_ns": t, "flips": flips, "sources": sources,
          "real": real, "gen": gen, "repeat": repeat}
    st.update(kw)
    return st


class HudTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.path = self.tmp / "hud.raw"
        self.hud = kedavra_hud.Hud(self.path)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def header(self):
        return struct.unpack("<8I", self.path.read_bytes()[:32])

    def test_rates_count_flips_not_game_frames(self):
        r = kedavra_hud.Rates()
        self.assertIsNone(r.update(status(1_000_000_000, 90, 30, 30, 60, 0)))
        rates = r.update(status(2_000_000_000, 180, 60, 60, 120, 0))
        self.assertEqual(rates["flips"], 90.0)
        self.assertEqual(rates["sources"], 30.0)
        items = kedavra_hud.items_for(status(0, 0, 0, 0, 0, 0), rates)
        self.assertEqual(items[0]["text"], "90")
        self.assertEqual(items[0]["sub"], "30 REAL")
        self.assertEqual(items[1]["text"], "x3")
        self.assertEqual(items[1]["label"], "AUTO")

    def test_off_shows_game_frames_not_flips(self):
        # Gamescope flips at the refresh rate for the Steam menu alone; with generation off
        # the ring must show the game's 25 fps, not 90.
        r = kedavra_hud.Rates()
        off = dict(state="off", auto=False, multiplier=1)
        r.update(status(1_000_000_000, 90, 25, 0, 0, 0, **off))
        rates = r.update(status(2_000_000_000, 180, 50, 0, 0, 0, **off))
        items = kedavra_hud.items_for(status(0, 0, 0, 0, 0, 0, **off), rates)
        self.assertEqual(items[0]["text"], "25")
        self.assertEqual(items[0]["sub"], "25 REAL")
        self.assertEqual(items[1]["text"], "OFF")

    def test_active_counts_new_frames_not_repeats(self):
        r = kedavra_hud.Rates()
        r.update(status(1_000_000_000, 90, 30, 30, 60, 0))
        rates = r.update(status(2_000_000_000, 180, 60, 55, 110, 15))
        items = kedavra_hud.items_for(status(0, 0, 0, 0, 0, 0), rates)
        self.assertEqual(items[0]["text"], "75")
        self.assertEqual(items[2]["label"], "PACE")

    def test_steam_ui_is_not_game_frames(self):
        # The Steam client as the base plane repaints at the refresh rate, uncapped: no game
        # FPS is shown for it.
        lv = kedavra_hud.live_for(status(0, 0, 0, 0, 0, 0, steam_ui=True),
                                  {"flips": 90.0, "sources": 90.0, "real": 0.0, "gen": 0.0, "repeat": 0.0})
        self.assertIsNone(lv["real"])
        self.assertIsNone(lv["fps"])

    def test_presented_cut_holds_count_as_repeats_on_hud(self):
        st = status(0, 0, 0, 0, 0, 0)
        rates = dict(flips=90, sources=30, real=30, gen=60, repeat=0,
                     flip_real=30, flip_gen=0, flip_repeat=60, flip_unknown=0,
                     flip_missed=0, flip_uneven=0)
        rows = kedavra_hud.items_for(st, rates)
        self.assertEqual(rows[0]["text"], "30")
        self.assertEqual(rows[2]["text"], "33.3")
        rates["flip_repeat"] = 0
        self.assertAlmostEqual(kedavra_hud.live_for(st, rates)["pace"], 1 / 3, places=5)
        rates["flip_unknown"] = 1
        self.assertIsNone(kedavra_hud.live_for(st,rates)["pace"])

    def test_partial_presentations_keep_fps_and_pace_visible(self):
        st = status(0, 0, 0, 0, 0, 0)
        rates = dict(flips=90, sources=31, real=30, gen=60, repeat=0,
                     flip_real=30, flip_gen=59, flip_repeat=0, flip_unknown=1,
                     flip_missed=0, flip_uneven=0)
        # Controller telemetry remains strict: no invented frames or PACE.
        self.assertIsNone(kedavra_hud.live_for(st, rates)["fps"])
        self.assertIsNone(kedavra_hud.live_for(st, rates)["pace"])
        rows = kedavra_hud.gfg_items(st, rates, {}, "standard")
        self.assertEqual(rows[0]["text"], "89+")
        self.assertEqual(rows[0]["label"], "FPS · 31 REAL")
        self.assertEqual(rows[-1]["label"], "PACE %")
        self.assertEqual(rows[-1]["text"], "98.8+")
        # A subsequent fully known interval returns the exact normal display.
        rates.update(flip_gen=60, flip_unknown=0)
        recovered = kedavra_hud.gfg_items(st, rates, {}, "standard")
        self.assertEqual(recovered[0]["text"], "90")
        self.assertEqual(recovered[-1]["text"], "100")

    def test_all_unknown_never_invents_fps_or_drops_pace_ring(self):
        st = status(0, 0, 0, 0, 0, 0)
        rates = dict(flips=90, sources=30, real=30, gen=60, repeat=0,
                     flip_real=0, flip_gen=0, flip_repeat=0, flip_unknown=90,
                     flip_missed=0, flip_uneven=0)
        rows = kedavra_hud.gfg_items(st, rates, {}, "standard")
        self.assertEqual(rows[0]["text"], "—")
        self.assertEqual(rows[-1]["label"], "PACE %")
        self.assertEqual(rows[-1]["text"], "—")
        self.assertEqual(kedavra_hud.render(st, rates, .88, rows)[:2],
                         kedavra_hud.render(st, rates, .88, kedavra_hud.gfg_items(
                             st, {**rates, "flip_real":30, "flip_gen":60, "flip_unknown":0}, {}, "standard"))[:2])

    def test_partial_display_does_not_count_unknown_as_unique(self):
        st = status(0, 0, 0, 0, 0, 0)
        rates = dict(flips=90, sources=30, real=30, gen=60, repeat=0,
                     flip_real=30, flip_gen=20, flip_repeat=30, flip_unknown=10,
                     flip_missed=0, flip_uneven=0)
        rows = kedavra_hud.items_for(st, rates)
        self.assertEqual(rows[0]["text"], "50+")
        self.assertEqual(rows[-1]["text"], "55.5+")

    def test_base_cap_label(self):
        items = kedavra_hud.items_for(status(0, 0, 0, 0, 0, 0, base_fps=40, auto=False), None)
        self.assertEqual(items[1]["label"], "CAP 40")
        self.assertEqual(items[1]["text"], "x2.25")
        items = kedavra_hud.items_for(status(0, 0, 0, 0, 0, 0, base_fps=24, auto=False), None)
        self.assertEqual(items[1]["text"], "x3.75")

    def test_auto_fractional_cap(self):
        # Auto at 35 fps on 90 Hz fills x2.6 (the scheduler's multiplier says 3).
        items = kedavra_hud.items_for(status(0, 0, 0, 0, 0, 0, cap_fps=35), None)
        self.assertEqual(items[1]["label"], "AUTO")
        self.assertEqual(items[1]["text"], "x2.6")
        items = kedavra_hud.items_for(status(0, 0, 0, 0, 0, 0, cap_fps=30), None)
        self.assertEqual(items[1]["text"], "x3")

    def test_publishes_bitmap_and_hides(self):
        self.hud.tick(True, status(1_000_000_000, 90, 30, 30, 60, 0))
        self.hud.tick(True, status(2_000_000_000, 180, 60, 60, 120, 0))
        magic, ver, w, h, corner, margin, seq, _ = self.header()
        self.assertEqual((magic, ver), (kedavra_hud.MAGIC, 1))
        self.assertGreater(w, 100)
        self.assertEqual(len(self.path.read_bytes()), 32 + w * h * 4)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o644)
        self.hud.tick(False, None)
        self.assertEqual(self.header()[2:4], (0, 0))

    def test_stale_engine_hides(self):
        self.hud.tick(True, status(1_000_000_000, 90, 30, 30, 60, 0))
        self.hud.tick(True, {"engine": "stale"})
        self.assertEqual(self.header()[2:4], (0, 0))

    def test_corners_are_transparent_panel_is_opaque(self):
        w, h, px = kedavra_hud.render(status(0, 0, 0, 0, 0, 0), None)
        self.assertEqual(px[3], 0)                                  # rounded corner
        mid = ((h // 2) * w + 2) * 4
        self.assertEqual(px[mid + 3], 255)


if __name__ == "__main__":
    unittest.main()


class HudCacheTest(unittest.TestCase):
    """3.1.2: rings drawn once per fill step and pasted with precomputed panel spans."""

    def test_cached_ring_draws_the_same_pixels(self):
        items = [{"size": 48, "w": 3.5, "frac": 0.613, "rgb": kedavra_hud.GREEN, "text": "55",
                  "style": "val", "label": "FPS"}]
        st = status(1, 0, 0, 0, 0, 0)
        first = kedavra_hud.render(st, None, 0.88, items)
        kedavra_hud._TILES.clear()
        kedavra_hud._ring_tile.cache_clear()
        kedavra_hud._spans.cache_clear()
        self.assertEqual(kedavra_hud.render(st, None, 0.88, items), first)
        # Uncached reference: the same tile drawn with the old full path.
        w, h, px = first
        cv = kedavra_hud.Canvas.plain(w, h)
        cv.px = bytearray(kedavra_hud._base(w, h, 0.88))
        self.assertEqual(kedavra_hud._spans(w, h, 0.88), [cv._span(y) for y in range(h)])

    def test_fill_steps(self):
        self.assertEqual(kedavra_hud.ring_frac(0.5001), 0.5)
        self.assertEqual(kedavra_hud.ring_frac(None), 0.0)
        self.assertEqual(kedavra_hud.ring_frac(1.7), 1.0)
        self.assertEqual(kedavra_hud.ring_frac(float("nan")), 0.0)
