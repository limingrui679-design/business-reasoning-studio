"""Compare two randomly assigned timed activities using a closed enrolment roster."""

import argparse
import csv
import json
import math
import random
from itertools import combinations
from pathlib import Path

from tools.pilot import CASES, answers, read_attempts, response_code

ARMS = ("worked", "counterexample")
CRITERIA = ("composition_0_or_1", "scope_0_or_1")
MAX_POINTS_PER_CASE = 4


def enrolments(paths):
    roster = {}
    for path in paths:
        state = json.loads(path.read_text())
        answers(state)
        if (
            not state["timed"]
            or state["stage"] != "diagnostic"
            or state["diagnostic"] is not None
        ):
            raise ValueError(
                "Use timed enrolment exports saved before the initial answer"
            )
        assignment = {k: state[k] for k in ("arm", "order", "flipped", "started")}
        previous = roster.setdefault(state["id"], assignment)
        if previous != assignment:
            raise ValueError("Conflicting enrolments for one attempt")
    if not roster:
        raise ValueError("No enrolments found")
    return roster


def randomization_test(scores):
    """Two-sided conditional test of the sharp null of no assignment effect."""
    pooled = sorted(scores["worked"] + scores["counterexample"])
    count = len(pooled)
    selected = min(ARMS, key=lambda a: len(scores[a]))
    size = len(scores[selected])
    total = sum(pooled)
    observed = abs(count * sum(scores[selected]) - size * total)
    allocations = math.comb(count, size)
    if allocations <= 100_000:
        extreme = sum(
            abs(count * sum(s) - size * total) >= observed
            for s in combinations(pooled, size)
        )
        return {
            "method": "exact",
            "allocations": allocations,
            "p_two_sided": extreme / allocations,
        }
    seed, draws = 20261203, 9999
    rng = random.Random(seed)
    extreme = sum(
        abs(count * sum(rng.sample(pooled, size)) - size * total) >= observed
        for _ in range(draws)
    )
    return {
        "method": "Monte Carlo",
        "seed": seed,
        "draws": draws,
        "p_two_sided": (extreme + 1) / (draws + 1),
    }


def compare(roster, records):
    cohorts = {arm: [] for arm in ARMS}
    by_id = {r["id"]: r for r in records}
    if len(by_id) != len(records) or by_id.keys() - roster.keys():
        raise ValueError("Duplicate or unregistered attempt in outcomes")
    for attempt, assignment in roster.items():
        record = by_id.get(attempt)
        if record and (
            not record["timed"] or any(record[k] != v for k, v in assignment.items())
        ):
            raise ValueError("Outcome does not match its timed enrolment")
        cohorts[assignment["arm"]].append(answers(record) if record else [])
    groups, scores = {}, {}
    for arm, rows in cohorts.items():
        n = len(rows)
        scores[arm] = [sum(row) for row in rows if len(row) == len(CASES)]
        earned = sum(map(sum, rows))
        missing = sum(len(CASES) - len(row) for row in rows)
        groups[arm] = {
            "assigned": n,
            "complete": len(scores[arm]),
            "missing_case_responses": missing,
            "observed_points": earned,
            "all_assigned_mean_bounds": [
                earned / n,
                (earned + MAX_POINTS_PER_CASE * missing) / n,
            ]
            if n
            else None,
        }
    a, b = [groups[arm]["all_assigned_mean_bounds"] for arm in ARMS]
    result = {
        "groups": groups,
        "worked_minus_counterexample_bounds": None,
        "randomization_test": None,
    }
    if a is not None and b is not None:
        result["worked_minus_counterexample_bounds"] = [a[0] - b[1], a[1] - b[0]]
        if all(g["missing_case_responses"] == 0 for g in groups.values()):
            result["randomization_test"] = randomization_test(scores)
    return result


def read_ratings(path, expected):
    filled = {}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"response_code", "case", *CRITERIA}
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError("Reader sheet is missing rubric columns")
        for row in reader:
            code = row["response_code"]
            if code not in expected or expected[code] != row["case"] or code in filled:
                raise ValueError("Unmatched or duplicate response on reader sheet")
            values = [row[k].strip() for k in CRITERIA]
            if any(v not in ("", "0", "1") for v in values):
                raise ValueError("Rubric entries must be blank, 0 or 1")
            filled[code] = dict(zip(CRITERIA, values, strict=True))
    return filled


def reader_agreement(records, paths):
    if paths[0].samefile(paths[1]):
        raise ValueError("Provide two independently completed sheets")
    expected = {
        response_code(r["id"], a["caseId"]): a["caseId"]
        for r in records
        for a in r["responses"]
    }
    left, right = [read_ratings(p, expected) for p in paths]
    result = {}
    for key in CRITERIA:
        cells = {"00": 0, "01": 0, "10": 0, "11": 0}
        for code in expected:
            l = left.get(code, {}).get(key)
            r = right.get(code, {}).get(key)
            if l and r:
                cells[l + r] += 1
        paired = sum(cells.values())
        agreed = cells["00"] + cells["11"]
        result[key] = {
            "expected": len(expected),
            "paired": paired,
            "missing_one_or_both": len(expected) - paired,
            "agreement_count": agreed,
            "agreement_rate": agreed / paired if paired else None,
            "reader1_reader2_counts": cells,
        }
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--assignments",
        type=Path,
        required=True,
        help="private folder of initial timed exports",
    )
    p.add_argument(
        "--outcomes",
        type=Path,
        required=True,
        help="private folder of voluntarily returned exports",
    )
    p.add_argument(
        "--readers", type=Path, nargs=2, help="two independently completed blinded CSVs"
    )
    args = p.parse_args()
    for folder in (args.assignments, args.outcomes):
        if not folder.is_dir():
            p.error(f"Missing directory: {folder}")
    if args.assignments.samefile(args.outcomes):
        p.error("Keep enrolments and outcomes in separate folders")
    roster = enrolments(sorted(args.assignments.glob("*.json")))
    records = read_attempts(sorted(args.outcomes.glob("*.json")))
    result = compare(roster, records)
    if args.readers:
        result["reader_agreement"] = reader_agreement(records, args.readers)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
