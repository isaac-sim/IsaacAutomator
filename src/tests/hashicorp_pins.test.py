#!/usr/bin/env python3

# HashiCorp security bulletin HCSEC-2026-64: nothing HashiCorp published on or after
# 2026-12-05 may come in until someone lifts these pins and caps on purpose

import re
import unittest
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_TERRAFORM_ROOTS = sorted(p.parent for p in (_ROOT / "src/terraform").glob("*/main.tf"))
_PACKER_TEMPLATES = sorted((_ROOT / "src/packer").glob("*/isaac-workstation.pkr.hcl"))

_ENTRY = re.compile(r'source\s*=\s*"((?:github\.com/)?hashicorp/[\w-]+)"\s*\n\s*version\s*=\s*"([^"]*)"')


def _has_upper_bound(constraint):
    # "~> 1" still lets in every later 1.x release, so it does not count
    for part in constraint.split(","):
        part = part.strip()
        if part.startswith("<") or re.fullmatch(r"=?\s*\d+(\.\d+)*", part):
            return True
    return False


def _required_providers(main_tf):
    block = re.search(r"required_providers\s*\{(.*?)\n  \}", main_tf.read_text(), re.S)
    return set(re.findall(r"^\s*(\w+)\s*=\s*\{", block.group(1), re.M)) if block else set()


class Test_HashicorpPins(unittest.TestCase):
    def test_found_what_to_check(self):
        self.assertEqual({p.name for p in _TERRAFORM_ROOTS}, {"alicloud", "aws", "azure", "gcp"})
        self.assertEqual(len(_PACKER_TEMPLATES), 3)

    def test_terraform_hashicorp_providers_are_capped(self):
        for root in _TERRAFORM_ROOTS:
            entries = _ENTRY.findall((root / "main.tf").read_text())
            self.assertTrue(entries, root.name)
            for source, constraint in entries:
                self.assertTrue(_has_upper_bound(constraint), f"{root.name}: {source} {constraint!r}")

    def test_every_provider_a_configuration_uses_is_declared(self):
        # an undeclared provider is fetched as hashicorp/<name> with no version limit at all
        for root in _TERRAFORM_ROOTS:
            used = set()
            for tf in root.rglob("*.tf"):
                text = tf.read_text()
                used |= set(re.findall(r'^\s*(?:resource|data)\s+"([a-z0-9]+)_', text, re.M))
                used |= set(re.findall(r'^\s*provider\s+"([a-z0-9]+)"', text, re.M))
            self.assertTrue(used, root.name)
            self.assertLessEqual(used, _required_providers(root / "main.tf"), root.name)

    def test_packer_hashicorp_plugins_are_capped(self):
        for template in _PACKER_TEMPLATES:
            entries = _ENTRY.findall(template.read_text())
            self.assertEqual(len(entries), 2, template)
            for source, constraint in entries:
                self.assertTrue(_has_upper_bound(constraint), f"{template.parent.name}: {source} {constraint!r}")

    def test_the_image_pins_terraform_and_packer(self):
        dockerfile = (_ROOT / "Dockerfile").read_text()
        for tool in ("terraform", "packer"):
            installs = re.findall(rf"apt-get install -q?y-?q? ({tool}[^\s;]*)", dockerfile)
            self.assertTrue(installs, tool)
            for spec in installs:
                self.assertRegex(spec, rf"^{tool}=\d+\.\d+\.\d+-\d+$")


if __name__ == "__main__":
    unittest.main()
