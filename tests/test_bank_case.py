import copy
import json
import unittest
from fractions import Fraction

from comparisons import followup as bank


class BankCaseTests(unittest.TestCase):
    def setUp(self):
        self.counts = bank.read_counts(bank.DATA / "cells.csv")
        self.case = json.loads((bank.ROOT / "docs/followup-case.json").read_text())
        self.key = json.loads((bank.ROOT / "comparisons/followup-key.json").read_text())
        self.source = json.loads((bank.DATA / "source.json").read_text())

    def test_tables_match_four_source_cells_and_known_case(self):
        rates, std = bank.verify_published(
            self.case, self.key, self.counts, self.source
        )
        self.assertEqual(sum(c[1] for c in self.counts.values()), 41188)
        self.assertEqual(sum(c[0] for c in self.counts.values()), 4640)
        self.assertEqual(rates, [Fraction(3853, 26144), Fraction(787, 15044)])
        self.assertEqual([round(float(r * 100), 1) for r in std], [14.7, 8.7])

    def test_weight_and_answer_mutation_is_caught(self):
        for target, field, value in (
            ("case", "weights", [0.5, 0.5]),
            ("case", "strata", list(reversed(self.case["strata"]))),
            ("key", "percentages", [14.7, 5.2]),
            ("key", "raw", "Telephone"),
        ):
            with self.subTest(target=target, field=field):
                c, k = copy.deepcopy(self.case), copy.deepcopy(self.key)
                (c if target == "case" else k)[field] = value
                with self.assertRaises(ValueError):
                    bank.verify_published(c, k, self.counts, self.source)

    def test_previous_campaign_count_is_distinct_from_current_recontacts(self):
        records = b"contact;previous;campaign;y\ncellular;0;8;no\ntelephone;2;1;yes\nunknown;0;1;yes\n"
        counts, totals = bank.aggregate(records)
        self.assertEqual(totals, (3, 2, 1))
        self.assertEqual(counts["cellular", "no"], (0, 1))
        self.assertEqual(counts["telephone", "yes"], (1, 1))

    def test_malformed_observations_and_hashes_rejected(self):
        for row in ("cellular;-1;no", "mobile;0;yes", "telephone;0;unknown"):
            with self.subTest(row=row), self.assertRaises(ValueError):
                bank.aggregate(("contact;previous;y\n" + row).encode())
        with self.assertRaisesRegex(ValueError, "checksum"):
            bank.check_hash(b"wrong", self.source["archive_sha256"])


if __name__ == "__main__":
    unittest.main()
