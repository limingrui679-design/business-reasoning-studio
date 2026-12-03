"""Score a voluntary cross-domain follow-up against the original, closed timed roster."""

import argparse
import json
import math
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean

from tools.data import ROOT
from tools.pilot import blinded, read_attempts
from tools.study import ARMS, compare, enrolments, randomization_test, reader_agreement

CASE = json.loads((ROOT / "docs/followup-case.json").read_text())
KEY = json.loads((ROOT / "comparisons/followup-key.json").read_text())
MIN_DELAY, MAX_DELAY = timedelta(days=2), timedelta(days=7)


def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamp must include a time zone")
    return dt


def assessment(row, original):
    if row.get("schema") != "studio.followup.v1" or row.get("caseId") != CASE["id"]:
        raise ValueError("Unknown follow-up version or task")
    if original["stage"] != "complete" or row["lessonFinished"] != original["finished"]:
        raise ValueError("Follow-up must match a completed original lesson")
    elapsed = timestamp(row["submitted"]) - timestamp(row["lessonFinished"])
    if elapsed < MIN_DELAY:
        raise ValueError("Follow-up predates the two-day return window")
    if row["conditions"] not in {"independent", "assisted_or_seen"}:
        raise ValueError("Missing or unrecognised conditions of completion")
    options = [*CASE["groups"], "tie"]
    if any(row[k] not in options for k in ("raw", "adjusted")):
        raise ValueError("Invalid contact-type response")
    rates = row["percentages"]
    if (
        not isinstance(rates, list)
        or len(rates) != 2
        or any(
            type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 100
            for v in rates
        )
    ):
        raise ValueError("Expected two percentage responses in [0, 100]")
    if (
        not isinstance(row["reason"], str)
        or not 1 <= len(row["reason"].strip()) <= 1500
    ):
        raise ValueError("Missing or overlong written response")
    score = sum(row[k] == KEY[k] for k in ("raw", "adjusted"))
    score += sum(
        abs(v - k) <= 0.0500001 for v, k in zip(rates, KEY["percentages"], strict=True)
    )
    return score, elapsed <= MAX_DELAY, row["conditions"] == "independent"


def analyse(roster, lessons, followups):
    # Reuse the original study's assignment validation, including arm, order and timing.
    compare(roster, lessons)
    by_id = {s["id"]: s for s in lessons}
    unique = {}
    for row in followups:
        key = row["attemptId"]
        if key not in roster or key not in by_id:
            raise ValueError("Unregistered follow-up or missing original lesson export")
        if key in unique and unique[key] != row:
            raise ValueError("Conflicting follow-up exports for one attempt")
        unique[key] = row
    scores = {arm: [] for arm in ARMS}
    counts = {arm: Counter() for arm in ARMS}
    blind_records = []
    for key, assignment in roster.items():
        arm = assignment["arm"]
        counts[arm]["assigned"] += 1
        if key in by_id and by_id[key]["stage"] == "complete":
            counts[arm]["lesson_completed"] += 1
        if key not in unique:
            continue
        row = unique[key]
        points, in_time, independent = assessment(row, by_id[key])
        counts[arm]["returned"] += 1
        counts[arm]["late"] += int(not in_time)
        counts[arm]["assisted_or_previously_seen"] += int(not independent)
        if in_time and independent:
            scores[arm].append(points)
            blind_records.append(
                {
                    "id": key,
                    "responses": [{"caseId": CASE["id"], "reason": row["reason"]}],
                }
            )
    groups = {}
    for arm in ARMS:
        c, observed = counts[arm], scores[arm]
        registered = c["assigned"]
        unknown = registered - len(observed)
        groups[arm] = {
            "registered": registered,
            "original_lesson_completed": c["lesson_completed"],
            "returned": c["returned"],
            "no_return": registered - c["returned"],
            "late_returns": c["late"],
            "assisted_or_seen_returns": c["assisted_or_previously_seen"],
            "eligible_independent_returns": len(observed),
            "eligible_mean_out_of_4": mean(observed) if observed else None,
            "all_registered_mean_bounds": [
                sum(observed) / registered,
                (sum(observed) + 4 * unknown) / registered,
            ]
            if registered
            else None,
        }
    a, b = (groups[arm]["all_registered_mean_bounds"] for arm in ARMS)
    diff = [a[0] - b[1], a[1] - b[0]] if a is not None and b is not None else None
    complete = diff is not None and all(
        len(scores[k]) == counts[k]["assigned"] for k in ARMS
    )
    return {
        "status": "registered" if roster else "no_registered_learners",
        "groups": groups,
        "worked_minus_counterexample_bounds": diff,
        "randomization_test": randomization_test(scores) if complete else None,
    }, blind_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("assignments", "lessons", "followups"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--blind-sheet", type=Path)
    parser.add_argument("--readers", type=Path, nargs=2)
    args = parser.parse_args()
    folders = (args.assignments, args.lessons, args.followups)
    if not all(p.is_dir() for p in folders) or len({p.resolve() for p in folders}) != 3:
        parser.error(
            "Provide separate existing private folders for assignments, lessons and follow-ups"
        )
    assignments = sorted(args.assignments.glob("*.json"))
    roster = enrolments(assignments) if assignments else {}
    lessons = read_attempts(sorted(args.lessons.glob("*.json")))
    returns = [json.loads(p.read_text()) for p in sorted(args.followups.glob("*.json"))]
    result, records = analyse(roster, lessons, returns)
    if args.blind_sheet:
        if args.blind_sheet.exists():
            parser.error("Choose a new path to avoid overwriting a reader's sheet")
        blinded(records, args.blind_sheet)
    if args.readers:
        result["reader_agreement"] = reader_agreement(records, args.readers)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
