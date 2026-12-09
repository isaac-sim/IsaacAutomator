#!/usr/bin/env python3

import importlib.machinery
import importlib.util
import unittest
from pathlib import Path

from src.python.config import c as config

_ROOT = Path(__file__).resolve().parents[2]


def _load_script(name):
    """Load a command script that has no .py extension by path."""
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(_ROOT / name))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


deploy_aws = _load_script("deploy-aws")
image_aws = _load_script("image-aws")

BLACKWELL_TYPES = ["g7e.2xlarge", "g7e.48xlarge", "g7.2xlarge", "g7.4xlarge", "g7.48xlarge"]


class Test_AwsInstanceTypes(unittest.TestCase):
    def test_image_types_match_deploy_types(self):
        self.assertEqual(
            image_aws.ImageAWSCommand.AWS_OVKIT_INSTANCE_TYPES,
            deploy_aws.DeployAWSCommand.AWS_OVKIT_INSTANCE_TYPES,
        )

    def test_blackwell_types_accepted(self):
        for value in BLACKWELL_TYPES:
            for command in (deploy_aws.DeployAWSCommand, image_aws.ImageAWSCommand):
                self.assertEqual(command.ovkit_instance_type_callback(None, None, value), value)


class Test_GenericDriverPackage(unittest.TestCase):
    def test_open_kernel_modules(self):
        # Blackwell GPUs (g7e, g7) run only with the open kernel modules
        self.assertTrue(config["generic_driver_apt_package"].endswith("-open"))

    def test_packer_image_uses_the_same_package(self):
        hcl = (_ROOT / "src/packer/aws/isaac-workstation.pkr.hcl").read_text()
        self.assertIn(f"generic_driver_apt_package='{config['generic_driver_apt_package']}'", hcl)


if __name__ == "__main__":
    unittest.main()
