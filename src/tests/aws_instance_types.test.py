#!/usr/bin/env python3

import unittest
from pathlib import Path

from src.python.config import c as config

_ROOT = Path(__file__).resolve().parents[2]


class Test_GenericDriverPackage(unittest.TestCase):
    def test_open_kernel_modules(self):
        # Blackwell GPUs (g7e, g7) run only with the open kernel modules
        self.assertTrue(config["generic_driver_apt_package"].endswith("-open"))

    def test_packer_image_uses_the_same_package(self):
        hcl = (_ROOT / "src/packer/aws/isaac-workstation.pkr.hcl").read_text()
        self.assertIn(f"generic_driver_apt_package='{config['generic_driver_apt_package']}'", hcl)


if __name__ == "__main__":
    unittest.main()
