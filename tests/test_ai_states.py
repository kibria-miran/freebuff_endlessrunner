"""Smoke tests for AI state handlers and player state modules."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from entities.states import HANDLERS


class TestAIStates(unittest.TestCase):
    def test_enemy_state_handlers_populated(self):
        self.assertIsInstance(HANDLERS, dict)
        self.assertGreater(len(HANDLERS), 0)
        for state_name, handler in HANDLERS.items():
            with self.subTest(state=state_name):
                self.assertTrue(callable(handler))


if __name__ == "__main__":
    unittest.main()
