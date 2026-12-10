#!/usr/bin/env python3

import unittest
from pathlib import Path

import yaml

_ROLES = Path(__file__).resolve().parents[1] / "ansible" / "roles"

# reboots that run directly, all in the nvidia-driver role, before the Isaac Sim build starts
ALLOWED_REBOOTS = {
    ("nvidia-driver", "nvidia-driver.azure.yml", "Azure / Reboot and wait"),
    ("nvidia-driver", "nvidia-driver.generic.yml", "NVIDIA GPU Driver / Reboot to load the new kernel modules"),
    ("nvidia-driver", "main.yml", "Reboot to reload NVIDIA kernel module after driver package upgrade"),
}


def _tasks(path):
    """Yield every task in a task file, including those in blocks."""

    def walk(tasks):
        for t in tasks or []:
            yield t
            for key in ("block", "rescue", "always"):
                yield from walk(t.get(key))

    yield from walk(yaml.safe_load(path.read_text()))


def _role_tasks():
    for path in sorted(_ROLES.glob("*/tasks/*.yml")):
        for t in _tasks(path):
            yield path.parts[-3], path.name, t


class Test_IsaacSimBuildRunsInTheBackground(unittest.TestCase):
    def test_no_reboot_while_isaac_sim_builds(self):
        # a reboot between the build start and the wait would end the build
        reboots = {(role, name, t.get("name")) for role, name, t in _role_tasks() if "reboot" in t}
        self.assertEqual(reboots, ALLOWED_REBOOTS)

    def test_handlers_flush_once_after_the_wait(self):
        flushes = [(role, name) for role, name, t in _role_tasks() if t.get("meta") == "flush_handlers"]
        self.assertEqual(flushes, [("isaac-workstation", "main.yml")])
        steps = [t.get("name") for t in _tasks(_ROLES / "isaac-workstation" / "tasks" / "main.yml")]
        self.assertLess(steps.index("Wait for the Isaac Sim build"), steps.index("Reboot if needed"))
        self.assertLess(steps.index("Reboot if needed"), steps.index("Finish the Isaac Sim install"))

    def test_rustdesk_settings_wait_for_the_desktop_session(self):
        # RustDesk takes settings through its server in the desktop session, up after the reboot
        steps = [t.get("name") for t in _tasks(_ROLES / "isaac-workstation" / "tasks" / "main.yml")]
        self.assertLess(steps.index("Reboot if needed"), steps.index("RustDesk settings"))

    def test_flush_runs_for_every_tag(self):
        flush = next(t for t in _tasks(_ROLES / "isaac-workstation" / "tasks" / "main.yml")
                     if t.get("meta") == "flush_handlers")
        self.assertEqual(flush.get("tags"), "always")

    def test_build_starts_before_the_desktop_and_isaac_lab(self):
        meta = yaml.safe_load((_ROLES / "isaac-workstation" / "meta" / "main.yml").read_text())
        order = [d["role"] for d in meta["dependencies"]]
        self.assertEqual(order, ["system", "nvidia-driver", "isaacsim-source", "remote-desktop", "isaaclab-source"])

    def test_wait_uses_the_started_build(self):
        start = next(t for t in _tasks(_ROLES / "isaacsim-source" / "tasks" / "install.yml")
                     if t.get("name") == "Start the Isaac Sim build")
        self.assertEqual(start.get("poll"), 0)
        wait = next(t for t in _tasks(_ROLES / "isaacsim-source" / "tasks" / "wait.yml") if "async_status" in t)
        self.assertIn(start["register"], wait["async_status"]["jid"])
        self.assertEqual(wait.get("become_user"), start.get("become_user"))
        self.assertGreaterEqual(wait["retries"] * wait["delay"], start["async"])


if __name__ == "__main__":
    unittest.main()
