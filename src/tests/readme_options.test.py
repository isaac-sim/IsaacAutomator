#!/usr/bin/env python3

# the option table in README.md must list what the deploy commands really take

import importlib.machinery
import importlib.util
import re
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import click

_ROOT = Path(__file__).resolve().parents[2]
_CLOUDS = {"AWS": "deploy-aws", "Azure": "deploy-azure", "GCP": "deploy-gcp", "Alibaba Cloud": "deploy-alicloud"}
# the long-standing alias of --instance-type; the table leaves it out
_UNLISTED = {"--isaac-workstation-instance-type"}


def _options(script):
    """{option names: option} of a deploy command, hidden options left out."""
    loader = importlib.machinery.SourceFileLoader(script.replace("-", "_"), str(_ROOT / script))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    with redirect_stdout(StringIO()):
        loader.exec_module(module)
    return {
        tuple(n for n in p.opts + p.secondary_opts if n not in _UNLISTED): p
        for p in module.main.params
        if isinstance(p, click.Option) and not p.hidden
    }


def _table():
    """{option names: (default cell, clouds)} from the README."""
    text = (_ROOT / "README.md").read_text()
    section = text.split("#### Complete Options Reference\n", 1)[1].split("\n### ", 1)[0]
    rows = {}
    for line in section.splitlines():
        if line.startswith("| `--"):
            names, default, clouds = [cell.strip() for cell in line.strip("|").split("|")]
            clouds = list(_CLOUDS) if clouds == "all" else clouds.split(", ")
            rows[tuple(re.findall(r"`(--[\w-]+)`", names))] = (default, clouds)
    return rows


class Test_ReadmeOptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = _table()
        cls.options = {cloud: _options(script) for cloud, script in _CLOUDS.items()}

    def test_every_option_is_listed_for_its_clouds(self):
        for cloud, options in self.options.items():
            listed = {names for names, (_, clouds) in self.table.items() if cloud in clouds}
            self.assertEqual(listed, set(options), cloud)

    def test_defaults_match(self):
        for cloud, options in self.options.items():
            for names, option in options.items():
                cell = self.table[names][0]
                default = option.default
                if isinstance(option.show_default, str) or callable(default) or default == "":
                    continue  # random, from the environment or looked up: the table says so in words
                if option.is_flag:
                    default = names[0] if default else names[1]
                elif names == ("--project",):
                    continue  # whatever gcloud is set to on this machine
                per_cloud = re.search(rf"{cloud} `([^`]*)`", cell)
                shown = per_cloud.group(1) if per_cloud else cell.strip("`")
                self.assertEqual(shown, str(default), f"{cloud} {names[0]}")


if __name__ == "__main__":
    unittest.main()
