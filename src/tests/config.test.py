#!/usr/bin/env python3

import unittest
from pathlib import Path

from src.python.config import c


class Test_ConfigPaths(unittest.TestCase):
    def test_paths_point_into_this_checkout(self):
        # /app in the container; the checkout itself elsewhere, as in CI
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(Path(c["app_dir"]), root)
        self.assertEqual(Path(c["state_dir"]), root / "state")
        for key in ("tests_dir", "ansible_dir", "terraform_dir"):
            self.assertTrue(Path(c[key]).is_dir(), key)


if __name__ == "__main__":
    unittest.main()
