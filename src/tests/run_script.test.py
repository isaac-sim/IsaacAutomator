#!/usr/bin/env python3

import os
import pty
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

_RUN = Path(__file__).resolve().parents[2] / "run"

# stands in for docker: reports the image as built and records the "docker run" arguments
_FAKE_DOCKER = """#!/bin/sh
if [ "$1" = "images" ]; then echo 0123456789ab; exit 0; fi
printf '%s\\n' "$@" > "$DOCKER_ARGS_FILE"
"""


class Test_RunScript(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        # ./run mounts its own folder, so run a copy of it from a scratch folder
        self.app = self.tmp / "app"
        self.app.mkdir()
        shutil.copy(_RUN, self.app / "run")
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        (bin_dir / "docker").write_text(_FAKE_DOCKER)
        (bin_dir / "docker").chmod(0o755)
        self.args_file = self.tmp / "docker-args"
        self.env = {
            **os.environ,
            "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
            "DOCKER_ARGS_FILE": str(self.args_file),
        }

    def _run(self, command, stdin):
        subprocess.run(
            ["bash", str(self.app / "run"), command],
            stdin=stdin,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=self.env,
            timeout=30,
            check=True,
        )
        return self.args_file.read_text().splitlines()

    def test_without_a_terminal_runs_without_a_tty(self):
        # "docker run -t" fails when stdin is not a terminal, as in scripts and CI
        args = self._run("./destroy my-deployment", subprocess.DEVNULL)
        self.assertEqual(args[0], "run")
        self.assertIn("-i", args)
        self.assertNotIn("-it", args)
        self.assertEqual(args[-2:], ["isaac_automator", "./destroy my-deployment"])

    def test_in_a_terminal_attaches_a_tty(self):
        primary, secondary = pty.openpty()
        try:
            args = self._run("bash", secondary)
        finally:
            os.close(primary)
            os.close(secondary)
        self.assertIn("-it", args)

    def test_creates_the_cli_state_folders(self):
        # ~/.aws, ~/.azure and ~/.config/gcloud link into these in the image;
        # az crashes on a dangling link
        self._run("az account list", subprocess.DEVNULL)
        for d in (".aws", ".azure", ".gcp"):
            self.assertTrue((self.app / "state" / d).is_dir(), d)


if __name__ == "__main__":
    unittest.main()
