import unittest
from py_modules.gfg_plugin.governor import PowerGovernor, HOLD_RATIO, DOWN_RATIO, PACE_RATIO

class RetryTest(unittest.TestCase):
    def make(self, mode, now):
        g = PowerGovernor(None, None, clock=lambda: now[0])
        g.objective, g.cap, g.tdp = mode, 40, 12.0
        g._limits = lambda: {"low": 4.0}
        g._note = lambda *a, **k: None
        g.stable = True
        g.stable_cap, g.stable_tdp = 40, 12.0
        return g

    def test_expiry_unlock_and_original_thresholds(self):
        for mode, delays in (("battery", [30,60,120,120]), ("autopilot", [60,120,180,180]), ("balanced", [300,600,1200,1800])):
            now = [1000.0]
            g = self.make(mode, now)
            self.assertEqual([g._retry_delay(i) for i in range(1,5)], delays)
            g._failed(40, 11.0)
            now[0] += delays[0] - 1
            self.assertTrue(g._stable_check(11.0))
            now[0] += 1
            self.assertEqual(g._stable_check(11.0), mode == "balanced")
            if mode != "balanced":
                self.assertEqual(HOLD_RATIO[mode], .93)
                self.assertEqual(PACE_RATIO[mode], .93)
                self.assertEqual(DOWN_RATIO, .95)

    def test_hardware_minimum_remains_locked(self):
        now = [1000.0]
        g = self.make("battery", now)
        g.tdp = 4.0
        g._failed(40, 4.0)
        now[0] += 100
        self.assertTrue(g._stable_check(4.0))

if __name__ == "__main__":
    unittest.main()
