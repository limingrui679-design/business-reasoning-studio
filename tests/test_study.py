import csv
import json
import tempfile
import unittest
from pathlib import Path

import test_pilot

from tools.pilot import blinded
from tools.study import compare, enrolments, randomization_test, reader_agreement


class StudyTest(unittest.TestCase):
    def setUp(self):
        # Use the two public teaching keys and the same state schema as the browser.
        fixture = test_pilot.PilotTest()
        fixture.setUp()
        self.complete = fixture.s
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def register(self, records):
        paths = []
        for i, record in enumerate(records):
            path = self.folder / f"{i}.json"
            path.write_text(
                json.dumps(
                    {
                        **record,
                        "stage": "diagnostic",
                        "activeMs": 0,
                        "diagnostic": None,
                        "responses": [],
                        "finished": None,
                    }
                )
            )
            paths.append(path)
        return enrolments(paths)

    def test_one_missing_and_one_partial_give_sharp_bounds(self):
        other = {**self.complete, "id": "b", "arm": "counterexample"}
        partial = {
            **other,
            "stage": "transfer",
            "finished": None,
            "responses": other["responses"][:1],
        }
        roster = self.register([self.complete, other, {**other, "id": "c"}])
        result = compare(roster, [self.complete, partial])
        self.assertEqual(
            result["groups"]["counterexample"]["all_assigned_mean_bounds"], [2, 8]
        )
        self.assertEqual(result["worked_minus_counterexample_bounds"], [0, 6])
        self.assertIsNone(result["randomization_test"])
        self.assertEqual(
            compare(roster, [])["worked_minus_counterexample_bounds"], [-8, 8]
        )
        with self.assertRaisesRegex(ValueError, "does not match"):
            compare(roster, [{**self.complete, "timed": False}])
        with self.assertRaisesRegex(ValueError, "unregistered"):
            compare(roster, [{**self.complete, "id": "unknown"}])

    def test_full_response_opens_test_and_empty_arm_is_undefined(self):
        counter = {**self.complete, "id": "counter", "arm": "counterexample"}
        roster = self.register([self.complete, counter])
        result = compare(roster, [self.complete, counter])
        self.assertEqual(result["worked_minus_counterexample_bounds"], [0, 0])
        self.assertEqual(result["randomization_test"]["p_two_sided"], 1)
        roster = self.register([self.complete, self.complete])
        self.assertEqual(len(roster), 1)
        self.assertIsNone(
            compare(roster, [self.complete])["worked_minus_counterexample_bounds"]
        )

    def test_assignment_inference_uses_people_and_ties(self):
        test = randomization_test({"worked": [8, 8, 8], "counterexample": [0, 0, 0]})
        self.assertEqual(
            test, {"method": "exact", "allocations": 20, "p_two_sided": 0.1}
        )
        test = randomization_test({"worked": [8] * 11, "counterexample": [0] * 11})
        self.assertEqual(test["method"], "Monte Carlo")
        self.assertGreater(test["p_two_sided"], 0)
        self.assertEqual(
            test, randomization_test({"worked": [8] * 11, "counterexample": [0] * 11})
        )

    def test_blind_disagreement_and_missing_ratings(self):
        files = [self.folder / "left.csv", self.folder / "right.csv"]
        blinded([self.complete], files[0])
        with files[0].open() as stream:
            rows = list(csv.DictReader(stream))
        cols = list(rows[0])
        for i, path in enumerate(files):
            with path.open("w", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=cols)
                writer.writeheader()
                writer.writerow(
                    {**rows[0], "composition_0_or_1": "0", "scope_0_or_1": str(i)}
                )
                writer.writerow(
                    {**rows[1], "composition_0_or_1": "1", "scope_0_or_1": ""}
                )
        scores = reader_agreement([self.complete], files)
        self.assertEqual(scores["composition_0_or_1"]["agreement_rate"], 1)
        self.assertEqual(scores["scope_0_or_1"]["reader1_reader2_counts"]["01"], 1)
        self.assertEqual(scores["scope_0_or_1"]["missing_one_or_both"], 1)
        self.assertEqual(scores["scope_0_or_1"]["agreement_count"], 0)
        with self.assertRaisesRegex(ValueError, "independently"):
            reader_agreement([self.complete], [files[0], files[0]])
