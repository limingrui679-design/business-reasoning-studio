"""Count reversals across pre-defined carrier/origin comparisons, using count cross-products."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from itertools import combinations

from tools.data import ROOT

CARRIERS = ("AA", "AS", "B6", "DL", "F9", "UA", "WN")
MIN_FLIGHTS = 150


def direction(delta):
    return (delta > 0) - (delta < 0)


def enumerate_comparisons():
    groups = defaultdict(dict)
    with (ROOT / "data/flights.csv").open() as f:
        for row in csv.DictReader(f):
            successes = int(row["on_time"])
            n = successes + int(row["late"])
            if row["carrier"] in CARRIERS and n >= MIN_FLIGHTS:
                groups[row["carrier"]][row["origin"]] = (successes, n)
    catalog = Counter()
    eligible_examples = {}
    for a, b in combinations(CARRIERS, 2):
        for i, j in combinations(sorted(groups[a].keys() & groups[b].keys()), 2):
            (s, n), (t, m) = groups[a][i], groups[a][j]
            (v, p), (w, q) = groups[b][i], groups[b][j]
            crude = direction((s + t) * (p + q) - (v + w) * (n + m))
            # Twice the standardized gap, brought to denominator n*m*p*q.
            standardized = direction((s * m + t * n) * p * q - (v * q + w * p) * n * m)
            kind = (
                "tie"
                if crude * standardized == 0
                else "reversed"
                if crude != standardized
                else "preserved"
            )
            catalog[kind] += 1
            if {a, b} == {"AA", "WN"} and {i, j} == {"CLT", "MCO"}:
                eligible_examples["east"] = kind
            if {a, b} == {"DL", "UA"} and {i, j} == {"SFO", "ORD"}:
                eligible_examples["west"] = kind
    assert eligible_examples == {"east": "reversed", "west": "preserved"}
    return {
        "carriers": CARRIERS,
        "minimum_completed_per_cell": MIN_FLIGHTS,
        "pair_comparisons": sum(catalog.values()),
        "outcomes": dict(sorted(catalog.items())),
        "chosen_examples": eligible_examples,
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    result = json.loads(json.dumps(enumerate_comparisons()))
    output = ROOT / "data/catalog.json"
    if a.write:
        output.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads(output.read_text())
    print(result)
