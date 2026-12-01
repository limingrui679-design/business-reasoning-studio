import csv
import json
import tempfile
import unittest
from pathlib import Path

from tools.pilot import answers, blinded, read_attempts, report


class PilotTest(unittest.TestCase):
    def setUp(self):
        t = "2026-12-01T12:00:00Z"
        self.s = {
            "version": 1,
            "id": "synthetic-qa",
            "arm": "worked",
            "timed": True,
            "started": t,
            "stage": "complete",
            "activeMs": 60000,
            "order": ["east", "west"],
            "flipped": {"east": False, "west": True},
            "finished": t,
            "diagnostic": {
                "choice": "insufficient",
                "reason": "Compare departments.",
                "at": t,
            },
            "responses": [
                {
                    "caseId": "east",
                    "groupOrder": ["American", "Southwest"],
                    "raw": "Southwest",
                    "adjusted": "American",
                    "percentages": [85.9, 81.1],
                    "reason": "=example for safe spreadsheet export",
                    "at": t,
                },
                {
                    "caseId": "west",
                    "groupOrder": ["Delta", "United"],
                    "raw": "Delta",
                    "adjusted": "Delta",
                    "percentages": [90.8, 87.4],
                    "reason": "Consider schedule mix.",
                    "at": t,
                },
            ],
        }

    def test_rubric_and_blinding(self):
        self.assertEqual(answers(self.s), [4, 4])
        self.assertEqual(report([self.s])[0]["mean_quantitative_out_of_8"], 8)
        self.assertIsNone(report([])[0]["mean_quantitative_out_of_8"])
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "blind.csv"
            blinded([self.s], p)
            with p.open() as f:
                rows = list(csv.DictReader(f))
            self.assertNotIn("arm", rows[0])
            self.assertFalse(any(r["explanation"].startswith("=") for r in rows))

    def test_partial_and_conflicting_copies(self):
        early = {
            **self.s,
            "stage": "transfer",
            "responses": self.s["responses"][:1],
            "finished": None,
        }
        with tempfile.TemporaryDirectory() as temp:
            paths = [Path(temp) / x for x in ["a", "b"]]
            for p, r in zip(paths, [self.s, early], strict=True):
                p.write_text(json.dumps(r))
            self.assertEqual(read_attempts(paths), [self.s])
            early["responses"] = [{**early["responses"][0], "raw": "American"}]
            paths[1].write_text(json.dumps(early))
            with self.assertRaises(ValueError):
                read_attempts(paths)

    def test_exposure_validation(self):
        with self.assertRaises(ValueError):
            answers({**self.s, "activeMs": 59000})
