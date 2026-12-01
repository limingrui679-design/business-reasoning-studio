"""Independent rational-arithmetic audit of source denominators and transfer keys."""

import csv
import hashlib
import json
from fractions import Fraction as F

from tools.data import ROOT, make_cases


def compute(item):
    raw, standardized = [], []
    for row in item["cells"]:
        raw.append(F(sum(c[0] for c in row), sum(c[1] for c in row)))
        standardized.append(sum(F(*c) for c in row) / len(row))
    return raw, standardized


def audit():
    data = ROOT / "data"
    cases = json.loads((ROOT / "docs/cases.json").read_text())
    assert cases == make_cases(data)
    files = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in data.glob("*.csv")
    }
    assert files == json.loads((data / "checksums.json").read_text())
    training = cases["training"]
    assert [sum(r[0] for r in row) for row in training["cells"]] == [1198, 557]
    assert [sum(r[1] for r in row) for row in training["cells"]] == [2691, 1835]
    common = [sum(row[j][1] for row in training["cells"]) / F(4526) for j in range(6)]
    adjusted = [
        sum(F(*x) * w for x, w in zip(row, common, strict=True))
        for row in training["cells"]
    ]
    assert [round(float(100 * x), 1) for x in adjusted] == [38.7, 43.0]
    flights = list(csv.DictReader((data / "flights.csv").read_text().splitlines()))
    assert len({(f["carrier"], f["origin"]) for f in flights}) == len(flights)
    for f in flights:
        assert int(f["scheduled"]) == sum(
            int(f[k]) for k in ["on_time", "late", "cancelled", "diverted", "unknown"]
        )
    counts = {
        k: sum(int(f[k]) for f in flights)
        for k in ["scheduled", "on_time", "late", "cancelled", "diverted", "unknown"]
    }
    details = {}
    for case, expect in zip(
        cases["transfer"], [(False, True), (False, False)], strict=True
    ):
        raw, adj = compute(case)
        assert ((raw[0] > raw[1]), (adj[0] > adj[1])) == expect
        details[case["id"]] = {
            "completed": sum(c[1] for row in case["cells"] for c in row),
            "raw_pct": [round(float(100 * v), 4) for v in raw],
            "common_mix_pct": [round(float(100 * v), 4) for v in adj],
            "crude_gap_points": round(float(100 * (raw[0] - raw[1])), 4),
            "common_mix_gap_points": round(float(100 * (adj[0] - adj[1])), 4),
        }
    diff = abs(
        details["east"]["crude_gap_points"] - details["west"]["crude_gap_points"]
    )
    assert diff < 0.1
    return {
        "source_rows": counts,
        "airport_carrier_cells": len(flights),
        "training_applicants": 4526,
        "transfer": details,
        "absolute_difference_in_observed_gaps_pp": round(diff, 4),
    }


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    results = audit()
    dest = ROOT / "data/audit.json"
    if args.write:
        dest.write_text(json.dumps(results, indent=2) + "\n")
    else:
        assert json.loads(dest.read_text()) == results
    print(json.dumps(results, indent=2))
