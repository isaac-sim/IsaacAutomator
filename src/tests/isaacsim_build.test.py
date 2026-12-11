#!/usr/bin/env python3

import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

_INSTALL = (
    Path(__file__).resolve().parents[1]
    / "ansible"
    / "roles"
    / "isaacsim-source"
    / "tasks"
    / "install.yml"
)

HINT = "needs packages that this instance cannot download"


def _task(name):
    for t in yaml.safe_load(_INSTALL.read_text()):
        if t.get("name") == name:
            return t
    raise KeyError(name)


def _run_build_step(build_sh):
    """Run the build step's shell with a stand-in build.sh, return (rc, output)."""
    script = _task("Start the Isaac Sim build")["shell"]
    with tempfile.TemporaryDirectory() as d:
        log = Path(d) / "isaacsim-build.log"
        (Path(d) / "build.sh").write_text("#!/bin/sh\n" + build_sh)
        (Path(d) / "build.sh").chmod(0o755)
        p = subprocess.run(
            ["bash", "-c", script.replace("/tmp/isaacsim-build.log", str(log))],
            cwd=d,
            capture_output=True,
            text=True,
        )
        return p.returncode, p.stdout


class Test_IsaacSimBuildStep(unittest.TestCase):
    def test_ansible_can_parse_the_command(self):
        # ansible splits a free-form command itself: a stray quote, even in a comment, breaks the play
        from ansible.parsing.splitter import split_args

        split_args(_task("Start the Isaac Sim build")["shell"])

    def test_success_prints_nothing(self):
        rc, out = _run_build_step("echo built\nexit 0\n")
        self.assertEqual(rc, 0)
        self.assertEqual(out, "")

    def test_failure_shows_the_log_and_its_exit_code(self):
        rc, out = _run_build_step("echo compiler error\nexit 3\n")
        self.assertEqual(rc, 3)
        self.assertIn("Isaac Sim build failed (exit 3)", out)
        self.assertIn("compiler error", out)
        self.assertNotIn(HINT, out)

    def test_unpublished_packman_package_gets_a_hint(self):
        rc, out = _run_build_step(
            "echo 'Package not found on specified remote servers! (name: kit-kernel)'\nexit 1\n"
        )
        self.assertEqual(rc, 1)
        self.assertIn(HINT, out)

    def test_unpublished_packman_package_in_a_wrapped_line_gets_a_hint(self):
        # as the build prints it: rich wraps the message at the console width
        rc, out = _run_build_step(
            "echo '                             Package not found on specified remote              '\n"
            "echo '                             servers! (name: kit-kernel, version:               '\n"
            "exit 1\n"
        )
        self.assertEqual(rc, 1)
        self.assertIn(HINT, out)

    def test_unpublished_pip_package_gets_a_hint(self):
        rc, out = _run_build_step(
            "echo 'ERROR: No matching distribution found for usd-ingest==0.2.1'\nexit 1\n"
        )
        self.assertEqual(rc, 1)
        self.assertIn(HINT, out)


class Test_EarlyBuildCheck(unittest.TestCase):
    def test_a_failed_build_stops_the_deploy_before_the_wait(self):
        names = [t.get("name") for t in yaml.safe_load(_INSTALL.read_text())]
        start = names.index("Start the Isaac Sim build")
        self.assertEqual(
            names[start + 1 : start + 3],
            [
                "Let the Isaac Sim build fetch its dependencies",
                "Check that the Isaac Sim build has not failed",
            ],
        )
        check = _task("Check that the Isaac Sim build has not failed")
        self.assertEqual(
            check["async_status"]["jid"], "{{ isaacsim_build_job.ansible_job_id }}"
        )
        self.assertIn("finished", check["failed_when"])


if __name__ == "__main__":
    unittest.main()
