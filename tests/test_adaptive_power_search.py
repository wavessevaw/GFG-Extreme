import unittest
from unittest.mock import Mock
from helpers import Clock
from gfg_plugin.governor import PowerGovernor, search_backoff


class AdaptivePowerSearchTest(unittest.TestCase):
    def setUp(self):
        self.clock = Clock()
        self.g = PowerGovernor(None, None, clock=self.clock)
        self.g.objective = "battery"
        self.g.cap = 30
        self.g.tdp = 9.0
        self.g.probe_from = 10.0
        self.g._write = Mock(return_value=True)

    def test_isolated_pace_dip_does_not_restore(self):
        self.assertFalse(self.g._search_guard(self.clock(), {"real": 30, "pace": .90}))
        self.clock.t += 1
        self.assertFalse(self.g._search_guard(self.clock(), {"real": 30, "pace": 1.0}))
        self.g._write.assert_not_called()

    def test_sustained_pace_drop_restores_previous_limit(self):
        bad = {"real": 30, "pace": .90}
        self.assertFalse(self.g._search_guard(self.clock(), bad))
        self.clock.t += 1
        self.assertTrue(self.g._search_guard(self.clock(), bad))
        self.g._write.assert_called_once_with(10.0, "search-rollback")
        self.assertIsNone(self.g.probe_from)
        self.assertEqual(self.g.floors[30], (9.0, self.clock()+8, 1))

    def test_severe_drop_restores_immediately(self):
        self.assertTrue(self.g._search_guard(self.clock(), {"real": 20, "pace": 1.0}))
        self.g._write.assert_called_once_with(10.0, "search-rollback")

    def test_write_failure_does_not_discard_rollback_target(self):
        self.g._write.return_value = False
        self.assertFalse(self.g._search_guard(self.clock(), {"real": 20, "pace": 1.0}))
        self.assertEqual(self.g.probe_from, 10.0)
        self.assertEqual(self.g.floors, {})

    def test_no_active_probe_does_not_interfere(self):
        self.g.probe_from = None
        self.assertFalse(self.g._search_guard(self.clock(), {"real": 20, "pace": .5}))
        self.g._write.assert_not_called()

    def test_other_experiment_does_not_interfere(self):
        self.assertFalse(self.g._search_guard(self.clock(), {"real": 20, "pace": .5, "experiment": True}))
        self.g._write.assert_not_called()

    def test_repeated_failure_backoff(self):
        self.assertEqual([search_backoff("battery", i) for i in range(1,8)], [8,16,32,64,128,180,180])

    def test_expired_floor_unlocks_stable_point(self):
        self.g.stable = True
        self.g._limits = Mock(return_value={"low": 4.0})
        self.g.floors[30] = (8.0, self.clock()+8, 1)
        self.assertTrue(self.g._stable_check(9.0))
        self.clock.t += 8
        self.assertFalse(self.g._stable_check(9.0))
        self.assertFalse(self.g.stable)
