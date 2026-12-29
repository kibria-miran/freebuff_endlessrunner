"""Smoke tests for config.json structure."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestConfig(unittest.TestCase):
    def test_config_json_valid(self):
        config_path = ROOT / "config.json"
        self.assertTrue(config_path.exists(), "config.json should exist at repo root")
        data = json.loads(config_path.read_text(encoding="utf-8"))
        self.assertIsInstance(data, dict)
        self.assertGreater(len(data), 0)


if __name__ == "__main__":
    unittest.main()
