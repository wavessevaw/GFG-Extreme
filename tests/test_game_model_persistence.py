"""Persistence errors must not poison a valid learned-point cache."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import helpers
from gfg_plugin.game_model import GameModelStore

class GameModelPersistenceTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.path = Path(work.name) / "model.json"
        self.now = 1000.0
        self.model = GameModelStore(self.path, clock=lambda: self.now)
        self.key = "app:42|90|cap40"

    def test_failed_replace_preserves_disk_and_allows_immediate_retry(self):
        self.assertTrue(self.model.record(self.key, "tdp", 12))
        initial = self.path.read_bytes()
        self.now += 60
        with patch("gfg_plugin.game_model.os.replace", side_effect=OSError("disk full")):
            self.assertFalse(self.model.record(self.key, "tdp", 11))
        self.assertEqual(self.path.read_bytes(), initial)
        self.assertEqual(list(self.path.parent.glob("*.tmp")), [])
        self.assertTrue(self.model.record(self.key, "tdp", 11))
        loaded = GameModelStore(self.path, clock=lambda: self.now)
        self.assertEqual(loaded.get(self.key)["tdp_w"], 11)
        self.assertFalse(self.model.record(self.key, "tdp", 10))

    def test_failed_owner_change_cannot_replace_valid_cache(self):
        self.assertTrue(self.model.record(self.key, "tdp", 12))
        before = self.path.read_bytes()
        self.now += 60
        self.model.owner = (1000, 1000)
        with patch("gfg_plugin.game_model.os.geteuid", return_value=0), patch(
            "gfg_plugin.game_model.os.chown", side_effect=OSError("denied")
        ):
            self.assertFalse(self.model.record(self.key, "tdp", 11))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(list(self.path.parent.glob("*.tmp")), [])

    def test_failed_floor_write_keeps_previous_valid_json(self):
        self.assertTrue(self.model.record_floor_failure("app:42|90", "cap40", 11))
        before = json.loads(self.path.read_text())
        with patch("gfg_plugin.game_model.os.replace", side_effect=OSError("read only")):
            self.assertFalse(self.model.record_floor_failure("app:42|90", "cap40", 10))
        self.assertEqual(json.loads(self.path.read_text()), before)
        self.assertEqual(list(self.path.parent.glob("*.tmp")), [])
