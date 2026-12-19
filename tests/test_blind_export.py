"""Protect the instructor's source files and any returned reader sheets."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import test_pilot

from tools.pilot import blinded


class BlindExportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.attempt = self.directory / "fixture.json"
        fixture = test_pilot.PilotTest()
        fixture.setUp()
        self.attempt.write_text(json.dumps(fixture.s))
        followup = []
        for option in ("assignments", "lessons", "followups"):
            folder = self.directory / option
            folder.mkdir()
            followup.extend(["--" + option, str(folder)])
        self.commands = {"pilot": [str(self.attempt)], "followup": followup}

    def run_export(self, name, target):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "tools." + name,
                *self.commands[name],
                "--blind-sheet",
                str(target),
            ],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            check=False,
        )

    def assert_rejected(self, name, target):
        result = self.run_export(name, target)
        self.assertEqual(result.returncode, 2)
        self.assertIn("--blind-sheet", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertFalse(result.stdout)

    def test_each_cli_creates_once_and_preserves_completed_work(self):
        for name in self.commands:
            with self.subTest(command=name):
                sheet = self.directory / (name + ".csv")
                result = self.run_export(name, sheet)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue(json.loads(result.stdout))
                with sheet.open(newline="") as stream:
                    self.assertIn("response_code", next(csv.reader(stream)))
                if os.name == "posix":
                    self.assertEqual(sheet.stat().st_mode & 0o077, 0)
                sheet.write_bytes(b"reader notes")
                self.assert_rejected(name, sheet)
                self.assertEqual(sheet.read_bytes(), b"reader notes")

    def test_original_attempt_and_its_hard_link_cannot_be_used_as_output(self):
        original = self.attempt.read_bytes()
        alias = self.directory / "same-file.csv"
        alias.hardlink_to(self.attempt)
        self.assert_rejected("pilot", self.attempt)
        self.assert_rejected("pilot", alias)
        self.assertEqual(self.attempt.read_bytes(), original)

    def test_missing_output_directory_does_not_print_a_success_report(self):
        for name in self.commands:
            with self.subTest(command=name):
                self.assert_rejected(name, self.directory / "absent" / "sheet.csv")

    @unittest.skipUnless(os.name == "posix", "requires local symbolic links")
    def test_each_cli_refuses_live_and_dangling_symlinks(self):
        original = self.attempt.read_bytes()
        dangling = self.directory / "absent"
        for name in self.commands:
            for i, destination in enumerate([self.attempt, dangling]):
                with self.subTest(command=name, target=i):
                    link = self.directory / f"{name}-{i}.csv"
                    link.symlink_to(destination)
                    self.assert_rejected(name, link)
                    self.assertTrue(link.is_symlink())
                    self.assertEqual(self.attempt.read_bytes(), original)
                    self.assertFalse(dangling.exists())

    def test_only_one_competing_export_can_create_the_sheet(self):
        sheet = self.directory / "race.csv"
        start = Barrier(2, timeout=10)

        def write(label):
            start.wait()
            try:
                blinded(
                    [
                        {
                            "id": "fixture",
                            "responses": [{"caseId": "test", "reason": label}],
                        }
                    ],
                    sheet,
                )
            except FileExistsError:
                return None
            return label

        with ThreadPoolExecutor(2) as pool:
            winners = [r for r in pool.map(write, ("one", "two")) if r]
        self.assertEqual(len(winners), 1)
        with sheet.open(newline="") as stream:
            self.assertEqual(
                [r["explanation"] for r in csv.DictReader(stream)], winners
            )
