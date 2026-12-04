import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sandbox.run import make_rig, play  # noqa: E402
from sandbox.vdeck import VGame, VModel  # noqa: E402


class StablePointTest(unittest.TestCase):
    def test_locks_then_starts_there_next_time(self):
        rig = make_rig(VGame("g", 45.0), objective="autopilot")
        play(rig, 900)
        g = rig.service.governor
        self.assertTrue(any(e["kind"] == "governor-stable" for e in rig.log if e["src"] == "governor"))
        gov = [e for e in rig.log if e["src"] == "governor"]
        kinds = [e["kind"] for e in gov]
        locked_at = len(kinds) - kinds[::-1].index("governor-stable")
        writes_after = [e for e in gov[locked_at:] if e["kind"] == "governor-tdp" and e["why"] == "window-held"]
        # Periodic retries are now intentional, but the remembered lock is retained.
        self.assertTrue(all(e["watts"] < e["was"] for e in writes_after))
        model = rig.service.governor.model
        stable = model.get("app:1245620|90|stable")
        self.assertIsNotNone(stable)
        # Next launch: no full-power measurement, the stable point at once.
        nxt = make_rig(VGame("g", 45.0), objective="autopilot")
        nxt.service.governor.model = model
        play(nxt, 30)
        phases = {r["phase"] for r in nxt.timeline}
        self.assertNotIn("measure", phases)
        self.assertEqual(nxt.timeline[-1]["point"], int(stable["point"]))

    def test_expired_floor_is_rechecked_without_buying_watts_with_lost_frames(self):
        for objective, cap in [("autopilot", 40), ("battery", 30)]:
            with self.subTest(objective=objective):
                load = {"capacity": 1.0}
                rig = make_rig(VGame("g", 45.0, lambda t: load["capacity"]), objective=objective)
                play(rig, 900)
                original = rig.power.tdp
                load["capacity"] = 1.16
                play(rig, 1800)
                self.assertTrue(any(e["kind"] == "governor-retry" for e in rig.log))
                self.assertEqual(rig.engine.cap, cap)
                rates = sorted(row["rate"] for row in rig.timeline[-300:])
                self.assertGreaterEqual(rates[14], 0.93 * cap)
                self.assertLessEqual(rig.power.tdp, original)
                if objective == "autopilot":
                    self.assertLess(rig.power.tdp, original)

    def test_lighter_scene_unlocks(self):
        load = {"v": 1.0}
        rig = make_rig(VGame("g", 45.0, lambda t: load["v"]), objective="autopilot")
        play(rig, 900)
        self.assertTrue(any(e["kind"] == "governor-stable" for e in rig.log if e["src"] == "governor"))
        tdp = rig.power.tdp
        load["v"] = 1.6
        play(rig, 300)
        self.assertLess(rig.power.tdp, tdp)


if __name__ == "__main__":
    unittest.main()
