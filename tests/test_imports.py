"""Smoke tests verifying all packages and modules import without error."""

import importlib
import os
import pkgutil
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

PACKAGES = ["core", "entities", "systems", "audio", "ui", "world"]


class TestImports(unittest.TestCase):
    def test_top_level_prince_runner_import(self):
        mod = importlib.import_module("prince_runner")
        self.assertTrue(hasattr(mod, "main"))

    def test_all_package_modules_import(self):
        for pkg_name in PACKAGES:
            pkg = importlib.import_module(pkg_name)
            if not hasattr(pkg, "__path__"):
                continue
            for _, mod_name, _ in pkgutil.walk_packages(pkg.__path__, prefix=f"{pkg_name}."):
                with self.subTest(module=mod_name):
                    importlib.import_module(mod_name)


if __name__ == "__main__":
    unittest.main()
