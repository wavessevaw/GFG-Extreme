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
        self.g.search_probe = True
        self.g.ceiling = 15.0
        self.g._write = Mock(return_value=True)
        self.good = {"ok": True, "real": 30, "p5": 30, "pace": 1.0, "search_coverage": True}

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
        self.g._write.assert_called_once_with(10.0, "search-rollback", force=True)
        self.assertIsNone(self.g.probe_from)
        self.assertEqual(self.g.search_at[30], self.clock()+8)
        self.assertEqual(self.g.search_failures[30], 1)

    def test_severe_drop_restores_immediately(self):
        self.assertTrue(self.g._search_guard(self.clock(), {"real": 20, "pace": 1.0}))
        self.g._write.assert_called_once_with(10.0, "search-rollback", force=True)

    def test_write_failure_does_not_discard_rollback_target(self):
        self.g._write.return_value = False
        self.assertTrue(self.g._search_guard(self.clock(), {"real": 20, "pace": 1.0}))
        self.assertEqual(self.g.probe_from, 10.0)
        self.assertEqual(self.g.floors, {})

    def test_no_active_probe_does_not_interfere(self):
        self.g.probe_from = None
        self.g.search_probe = False
        self.assertFalse(self.g._search_guard(self.clock(), {"real": 20, "pace": .5}))
        self.g._write.assert_not_called()

    def test_other_experiment_does_not_interfere(self):
        self.assertTrue(self.g._search_guard(self.clock(), {"real": 20, "pace": .5, "experiment": True}))
        self.g._write.assert_called_once_with(10.0, "search-rollback", force=True)

    def test_repeated_failure_backoff(self):
        self.assertEqual([search_backoff("battery", i) for i in range(1,8)], [8,16,32,64,128,180,180])

    def test_stable_point_probe_waits_for_cooldown(self):
        self.g.search_probe = False
        self.g.probe_from = None
        self.g.stable = True
        self.g._limits = Mock(return_value={"low": 4.0})
        self.g._maybe_search(self.clock(), 9.0, self.good)
        self.g._write.assert_not_called()
        self.clock.t += 8
        self.g._write.side_effect = lambda watts, why: setattr(self.g, "tdp", watts) or True
        self.g._maybe_search(self.clock(), 9.0, self.good)
        self.g._write.assert_called_once_with(8.0, "adaptive-search")
        self.assertTrue(self.g.search_probe)
        self.assertEqual(self.g.probe_from, 9.0)

    def test_profile_bounds(self):
        for mode, first, maximum in (("battery",8,180),("autopilot",10,240),("balanced",300,1800),("quality",300,1800)):
            with self.subTest(mode=mode):
                self.assertEqual(search_backoff(mode,1), first)
                self.assertEqual(search_backoff(mode,1000000), maximum)

    def test_quality_and_balance_keep_original_policy(self):
        self.g.search_probe = False
        self.g.probe_from = None
        self.g.stable = True
        self.g._limits = Mock(return_value={"low": 4.0})
        self.g.search_at[30] = self.clock()-1
        for mode in ("balanced", "quality"):
            self.g.objective = mode
            self.g._maybe_search(self.clock(), 5.0, self.good)
        self.g._write.assert_not_called()

    def test_thermal_cancel_never_restores_power(self):
        self.g._cancel_search(self.clock(), "thermal")
        self.assertFalse(self.g.search_probe)
        self.assertIsNone(self.g.probe_from)
        self.g._write.assert_not_called()

    def test_accepted_step_keeps_new_stable_point(self):
        self.g.stable = True
        self.g.search_failures[30] = 4
        self.g.floors[30] = (9.0, self.clock()+300, 1)
        self.assertTrue(self.g._finish_search(self.clock(), True))
        self.assertEqual(self.g.stable_tdp, 9.0)
        self.assertTrue(self.g.stable)
        self.assertFalse(self.g.search_probe)
        self.assertNotIn(30, self.g.floors)
        self.assertNotIn(30, self.g.search_failures)
        self.assertEqual(self.g.search_at[30], self.clock()+8)
        self.g._write.assert_not_called()

    def test_virtual_capped_game_rechecks_high_stable_limit(self):
        from sandbox.vdeck import VPower
        power = VPower(user_tdp=15.0)
        clock = Clock()
        events = []
        g = PowerGovernor(power, None, clock=clock, journal=lambda kind, **kw: events.append((kind, kw)))
        g._start("game", "autopilot")
        g.cap, g.epoch = 30, 1
        g.stable, g.stable_cap, g.stable_tdp = True, 30, 15.0
        g.window_start = clock()
        for _ in range(260):
            clock.t += 1
            power.draw = power.tdp - .2
            holds = power.tdp >= 9.0
            g.tick({"game": True, "key": "game", "objective": "autopilot",
                    "cap": 30, "epoch": 1, "real": 30 if holds else 24,
                    "pace": 1.0 if holds else .8, "draw_w": power.draw, "temp_c": 60})
        self.assertEqual(power.tdp, 9.0)
        accepted = [kw["tdp_w"] for kind, kw in events if kind == "governor-search-accepted"]
        self.assertEqual(accepted, [14, 13, 12, 11, 10, 9])
        self.assertTrue(any(kind == "governor-search-rejected" for kind, _ in events))

    def test_failed_rollback_remains_mandatory_even_after_good_sample(self):
        self.g._write.return_value = False
        self.g._search_guard(self.clock(), {"real": 20, "pace": 1.0})
        self.assertTrue(self.g.search_restore_pending)
        self.g._write.return_value = True
        self.clock.t += 1
        self.assertTrue(self.g._search_guard(self.clock(), {"real": 30, "pace": 1.0}))
        self.assertFalse(self.g.search_restore_pending)
        self.assertFalse(self.g.search_probe)
        self.assertEqual(self.g.search_failures[30], 1)
        self.g._write.assert_called_with(10.0, "search-rollback", force=True)

    def test_rejected_probe_cannot_be_accepted_after_write_failure(self):
        self.g._write.return_value = False
        self.assertFalse(self.g._finish_search(self.clock(), False))
        self.g._write.return_value = True
        self.assertTrue(self.g._finish_search(self.clock(), True))
        self.assertEqual(self.g.search_failures[30], 1)
        self.g._write.assert_called_with(10.0, "search-rollback", force=True)

    def test_write_tracks_verified_observed_tdp(self):
        g = PowerGovernor(Mock(), None, clock=self.clock)
        g.ceiling, g.tdp = 15.0, 10.0
        g._limits = Mock(return_value={"low": 4.0})
        g.actuator.set_tdp_w.return_value = {"success": True, "state": {"observed_tdp_w": 9.0}}
        self.assertTrue(g._write(9.2, "rounding"))
        self.assertEqual(g.tdp, 9.0)

    def test_unverified_actuator_rollback_restores_player_limits(self):
        self.g.owned = True
        self.g.actuator = Mock()
        self.g._act = Mock(return_value={"owned": False})
        self.g.actuator.restore_if_owned.return_value = {"success": True, "restored": True}
        self.g._write.return_value = False
        self.assertFalse(self.g._finish_search(self.clock(), False))
        self.g.actuator.restore_if_owned.assert_called_once()
        self.assertFalse(self.g.owned)
        self.assertFalse(self.g.search_probe)
        self.assertTrue(self.g.paused)

    def test_boost_interrupt_does_not_override_external_slider(self):
        self.g.owned = True
        self.g._verified = Mock(return_value={"external_change": True})
        self.g.interrupt_search(self.clock(), 60)
        self.g._write.assert_not_called()
        self.assertFalse(self.g.owned)
        self.assertFalse(self.g.search_probe)
        self.assertEqual(self.g.tdp, 10.0)

    def test_boost_interrupt_respects_thermal_priority(self):
        self.g.owned = True
        self.g._verified = Mock(return_value={"external_change": False})
        self.g._thermal = Mock()
        self.g.interrupt_search(self.clock(), 90)
        self.g._write.assert_not_called()
        self.g._thermal.assert_called_once_with(self.clock(), 90)
        self.assertFalse(self.g.search_probe)

    def test_quantized_noop_does_not_start_probe(self):
        self.g.search_probe = False
        self.g.probe_from = None
        self.g.stable = True
        self.g._limits = Mock(return_value={"low": 4.0})
        self.g.search_at[30] = self.clock()
        self.g._maybe_search(self.clock(), 9.0, self.good)
        self.assertFalse(self.g.search_probe)
        self.assertEqual(self.g.search_at[30], self.clock()+8)

    def test_sparse_telemetry_never_authorizes_new_probe(self):
        self.g.search_probe = False
        self.g.probe_from = None
        self.g.stable = True
        self.g._limits = Mock(return_value={"low": 4.0})
        self.g.search_at[30] = self.clock()
        self.g._maybe_search(self.clock(), 9.0, {**self.good, "search_coverage": False})
        self.g._write.assert_not_called()

    def test_sparse_telemetry_does_not_accept_lower_point(self):
        self.g._decide(self.clock(), {**self.good, "search_coverage": False}, 60)
        self.g._write.assert_called_once_with(10.0, "search-rollback", force=True)
        self.assertFalse(self.g.search_probe)

    def test_initial_probe_recovery_retries_without_forgetting_target(self):
        g = self.g
        g.search_probe = False
        g._write.return_value = False
        g._restore_acquisition(10.0, "step-dipped")
        self.assertEqual(g.acquisition_restore, (10.0, "step-dipped", 30, 9.0))
        self.assertEqual(g.probe_from, 10.0)
        self.assertEqual(g.floors, {})
        g._write.return_value = True
        g._retry_acquisition_restore()
        self.assertIsNone(g.acquisition_restore)
        self.assertIsNone(g.probe_from)
        self.assertEqual(g.floors[30][0], 9.0)
        self.assertEqual(g._write.call_count, 2)

    def test_window_rejection_keeps_initial_rollback_pending(self):
        g = self.g
        g.search_probe = False
        g._write.return_value = False
        g._decide(self.clock(), {"ok": False, "reason": "below-cap", "real": 24}, 60)
        self.assertIsNotNone(g.acquisition_restore)
        self.assertEqual(g.probe_from, 10.0)

    def test_failed_initial_write_does_not_create_probe(self):
        g = self.g
        g.search_probe = False
        g.probe_from = None
        g.tdp = 15.0
        g._write.return_value = False
        g._first_level(30)
        self.assertIsNone(g.probe_from)

    def test_thermal_limit_precedes_profile_switch_during_search(self):
        from sandbox.vdeck import VPower
        power = VPower(user_tdp=15.0)
        g = PowerGovernor(power, None, clock=self.clock)
        g._start("game", "autopilot")
        g.cap, g.epoch = 30, 1
        g._write(9.0, "test")
        g.search_probe, g.probe_from = True, 10.0
        g.tick({"game": True, "key": "game", "objective": "quality",
                "cap": 30, "epoch": 1, "real": 30, "pace": 1.0,
                "draw_w": 9.0, "temp_c": 90})
        self.assertFalse(g.search_probe)
        self.assertLessEqual(power.tdp, 9.0)
        self.assertLessEqual(g.thermal_ceiling, 9.0)

    def test_partial_search_write_forces_recovery_before_learning(self):
        g = self.g
        g.search_probe = False
        g.probe_from = None
        g.stable = True
        g.owned = True
        g._limits = Mock(return_value={"low": 4.0})
        g._act = Mock(return_value={"owned": True})
        g.search_at[30] = self.clock()
        g._write.side_effect = [False, False, True]
        g._maybe_search(self.clock(), 9.0, self.good)
        self.assertTrue(g.search_restore_pending)
        self.assertTrue(g.search_probe)
        self.assertEqual(g.probe_from, 9.0)
        g._search_guard(self.clock(), {"real": 30, "pace": 1.0})
        self.assertFalse(g.search_probe)
        self.assertFalse(g.search_restore_pending)
        g._write.assert_called_with(9.0, "search-rollback", force=True)

    def test_boost_retries_pending_acquisition_recovery(self):
        g = self.g
        g.owned = True
        g.search_probe = False
        g.acquisition_restore = (10.0, "step-dipped", 30, 9.0)
        g.interrupt_search(self.clock(), 60)
        self.assertIsNone(g.acquisition_restore)
        self.assertIsNone(g.probe_from)
        g._write.assert_called_once_with(10.0, "step-dipped", force=True)

    def test_boost_does_not_suspend_player_limit_restore(self):
        g = self.g
        g.restore_pending = True
        g.stop = Mock()
        g.interrupt_search(self.clock(), 60)
        g.stop.assert_called_once_with("retry-restore")
