import tempfile
import unittest
from copy import deepcopy
from datetime import timedelta
from pathlib import Path

import test_pilot
from tools.followup import CASE, KEY, analyse, timestamp
from tools.pilot import blinded
from tools.study import reader_agreement


class FollowupStudyTests(unittest.TestCase):
    def setUp(self):
        fixture = test_pilot.PilotTest()
        fixture.setUp()
        first = fixture.s
        second = dict(deepcopy(first), id="test-other", arm="counterexample")
        self.lessons = [first, second]
        self.roster = {
            r["id"]: {k: r[k] for k in ("started", "arm", "order", "flipped")}
            for r in self.lessons
        }
        self.row = {
            "schema": "studio.followup.v1",
            "attemptId": first["id"],
            "caseId": CASE["id"],
            "lessonFinished": first["finished"],
            "submitted": self.at(48),
            "raw": KEY["raw"],
            "adjusted": KEY["adjusted"],
            "percentages": [round(x, 1) for x in KEY["percentages"]],
            "reason": "= Compare subscriptions under the same planned mix.",
            "conditions": "independent",
        }

    def at(self, hours):
        return (
            timestamp(self.lessons[0]["finished"]) + timedelta(hours=hours)
        ).isoformat()

    def test_counts_windows_and_retains_every_registered_person(self):
        for hour in (48, 168):
            row = dict(self.row, submitted=self.at(hour))
            result, records = analyse(self.roster, self.lessons, [row, row])
            self.assertEqual(
                result["groups"]["worked"]["all_registered_mean_bounds"], [4, 4]
            )
            self.assertEqual(
                result["groups"]["counterexample"]["all_registered_mean_bounds"], [0, 4]
            )
            self.assertEqual(result["worked_minus_counterexample_bounds"], [0, 4])
            self.assertEqual(len(records), 1)
            self.assertIsNone(result["randomization_test"])
        with self.assertRaisesRegex(ValueError, "two-day"):
            analyse(
                self.roster, self.lessons, [dict(self.row, submitted=self.at(47.999))]
            )
        for row in (
            dict(self.row, submitted=self.at(168.001)),
            dict(self.row, conditions="assisted_or_seen"),
        ):
            result, records = analyse(self.roster, self.lessons, [row])
            arm = result["groups"]["worked"]
            self.assertEqual(
                (arm["returned"], arm["eligible_independent_returns"]), (1, 0)
            )
            self.assertEqual(result["worked_minus_counterexample_bounds"], [-4, 4])
            self.assertEqual(records, [])

    def test_changes_to_a_return_or_an_unregistered_response_fail(self):
        for row in (
            dict(self.row, percentages=[None, 0]),
            dict(self.row, percentages=[float("nan"), 1]),
            dict(self.row, attemptId="missing"),
            dict(self.row, lessonFinished=self.at(2)),
            dict(self.row, conditions=""),
            dict(self.row, reason=" "),
        ):
            with self.assertRaises(ValueError):
                analyse(self.roster, self.lessons, [row])
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            analyse(
                self.roster,
                self.lessons,
                [self.row, dict(self.row, reason="Changed answer")],
            )
        with self.assertRaisesRegex(ValueError, "timed enrolment"):
            analyse(self.roster, [dict(self.lessons[0], arm="counterexample")], [])

    def test_empty_roster_yields_no_estimate_and_missing_full_lesson_is_rejected(self):
        result, rows = analyse({}, [], [])
        self.assertEqual(result["status"], "no_registered_learners")
        self.assertIsNone(result["groups"]["worked"]["all_registered_mean_bounds"])
        self.assertIsNone(result["worked_minus_counterexample_bounds"])
        with self.assertRaisesRegex(ValueError, "missing original"):
            analyse(self.roster, [], [self.row])
        self.assertFalse(rows)

    def test_blind_sheet_and_randomization_on_complete_data(self):
        second = dict(self.row, attemptId="test-other", percentages=[0, 0])
        result, rec = analyse(self.roster, self.lessons, [self.row, second])
        self.assertEqual(result["worked_minus_counterexample_bounds"], [2, 2])
        self.assertEqual(result["randomization_test"]["allocations"], 2)
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "a.csv", Path(t) / "b.csv"
            blinded(rec, a)
            b.write_bytes(a.read_bytes())
            self.assertNotIn(self.row["attemptId"], a.read_text())
            self.assertNotIn("counterexample", a.read_text())
            self.assertIn("'= Compare", a.read_text())
            self.assertEqual(
                reader_agreement(rec, (a, b))["composition_0_or_1"][
                    "missing_one_or_both"
                ],
                2,
            )


if __name__ == "__main__":
    unittest.main()
