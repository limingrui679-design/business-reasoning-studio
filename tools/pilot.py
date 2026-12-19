"""Summarize voluntarily provided local exports and produce a condition-blind explanation sheet."""

import argparse
import csv
import hashlib
import json
import math
import os
from datetime import datetime
from pathlib import Path
from statistics import mean

from tools.audit import compute
from tools.data import ROOT

CASES = {
    c["id"]: c for c in json.loads((ROOT / "docs/cases.json").read_text())["transfer"]
}
STAGES = ["diagnostic", "feedback", "transfer", "complete"]


def answers(record):
    if (
        record["version"] != 1
        or not isinstance(record["id"], str)
        or not record["id"].strip()
        or record["arm"] not in ("worked", "counterexample")
        or type(record["timed"]) is not bool
    ):
        raise ValueError("unrecognised assignment or version")
    if record["stage"] not in STAGES or sorted(record["order"]) != sorted(CASES):
        raise ValueError("invalid case order or stage")
    if set(record["flipped"]) != set(CASES) or not all(
        type(v) is bool for v in record["flipped"].values()
    ):
        raise ValueError("invalid group display assignment")
    start = datetime.fromisoformat(record["started"].replace("Z", "+00:00"))
    responses = record["responses"]
    if [x["caseId"] for x in responses] != record["order"][: len(responses)]:
        raise ValueError("responses do not follow assigned order")
    if (
        len(responses) > 2
        or (record["stage"] == "complete") != (len(responses) == 2)
        or ((record["stage"] == "complete") != bool(record["finished"]))
    ):
        raise ValueError("inconsistent completion")
    if record["stage"] in ("diagnostic", "feedback") and responses:
        raise ValueError("early transfer response")
    if record["stage"] == "diagnostic" and (
        record["diagnostic"] is not None or record["activeMs"] != 0
    ):
        raise ValueError("inconsistent initial export")
    if not math.isfinite(record["activeMs"]) or record["activeMs"] < 0:
        raise ValueError("invalid exposure")
    if record["timed"] and (
        record["activeMs"] > 60000
        or (record["stage"] in ("transfer", "complete") and record["activeMs"] != 60000)
    ):
        raise ValueError("incorrect timed exposure")
    previous = start
    if record["stage"] != "diagnostic":
        pre = record["diagnostic"]
        if (
            pre["choice"] not in ("supports", "insufficient", "opposite")
            or not pre["reason"].strip()
        ):
            raise ValueError("missing initial judgement")
        previous = datetime.fromisoformat(pre["at"].replace("Z", "+00:00"))
        if previous < start:
            raise ValueError("initial response predates start")
    scores = []
    for r in responses:
        item = CASES[r["caseId"]]
        raw, adjusted = compute(item)
        displayed = (
            list(reversed(item["groups"]))
            if record["flipped"][item["id"]]
            else item["groups"]
        )
        vals = r["percentages"]
        if (
            r["groupOrder"] != displayed
            or len(vals) != 2
            or any(
                type(v) not in (float, int) or not math.isfinite(v) or not 0 <= v <= 100
                for v in vals
            )
        ):
            raise ValueError("invalid response values or displayed order")
        if (
            not all(r[k] in [*item["groups"], "tie"] for k in ("raw", "adjusted"))
            or not r["reason"].strip()
        ):
            raise ValueError("incomplete decision")
        when = datetime.fromisoformat(r["at"].replace("Z", "+00:00"))
        if when < previous:
            raise ValueError("reversed timestamps")
        previous = when

        def winner(pair, groups):
            return "tie" if pair[0] == pair[1] else groups[int(pair[1] > pair[0])]

        correct = [
            r["raw"] == winner(raw, item["groups"]),
            r["adjusted"] == winner(adjusted, item["groups"]),
        ]
        correct += [
            abs(float(100 * adjusted[item["groups"].index(name)]) - v) <= 0.0500001
            for name, v in zip(displayed, vals, strict=True)
        ]
        scores.append(sum(correct))
    if record["stage"] == "complete" and record["finished"] != responses[-1]["at"]:
        raise ValueError("completion timestamp disagrees with last response")
    return scores


def read_attempts(paths):
    latest = {}
    for p in paths:
        record = json.loads(p.read_text())
        answers(record)
        prior = latest.get(record["id"])
        if prior:
            if any(
                prior[k] != record[k]
                for k in ("started", "arm", "timed", "order", "flipped")
            ):
                raise ValueError("conflicting copies of the same assignment")
            early, late = sorted(
                [prior, record],
                key=lambda r: (
                    len(r["responses"]),
                    STAGES.index(r["stage"]),
                    r["activeMs"],
                ),
            )
            if early["responses"] != late["responses"][: len(early["responses"])] or (
                early["diagnostic"] and early["diagnostic"] != late["diagnostic"]
            ):
                raise ValueError("conflicting first responses")
            record = late
        latest[record["id"]] = record
    return list(latest.values())


def report(records):
    summary = []
    for timed in (True, False):
        for arm in ("worked", "counterexample"):
            cohort = [r for r in records if r["timed"] == timed and r["arm"] == arm]
            done = [r for r in cohort if r["stage"] == "complete"]
            summary.append(
                {
                    "mode": "timed" if timed else "self-paced",
                    "arm": arm,
                    "provided_attempts": len(cohort),
                    "provided_completed": len(done),
                    "provided_partial": len(cohort) - len(done),
                    "mean_quantitative_out_of_8": mean(sum(answers(r)) for r in done)
                    if done
                    else None,
                }
            )
    return summary


def response_code(attempt_id, case_id):
    return hashlib.sha256((attempt_id + "/" + case_id).encode()).hexdigest()[:16]


def _private_file(path, flags):
    return os.open(path, flags, 0o600)


def blinded(records, path):
    rows = []
    for r in records:
        for a in r["responses"]:
            code = response_code(r["id"], a["caseId"])
            rows.append([code, a["caseId"], a["reason"], "", ""])
    # One exclusive create protects existing files and dangling links, even in a race.
    with open(path, "x", encoding="utf-8", newline="", opener=_private_file) as f:
        w = csv.writer(f)
        w.writerow(
            [
                "response_code",
                "case",
                "explanation",
                "composition_0_or_1",
                "scope_0_or_1",
            ]
        )
        for row in sorted(rows):
            # Spreadsheet readers must display an explanation beginning with punctuation as text.
            if str(row[2]).lstrip().startswith(("=", "+", "-", "@")):
                row[2] = "'" + row[2]
            w.writerow(row)


def export_blind_sheet(parser, records, path):
    if path is None:
        return
    try:
        blinded(records, path)
    except FileExistsError:
        parser.error("--blind-sheet requires an unused filename. Choose a new path.")
    except OSError as error:
        parser.error(f"Cannot write --blind-sheet ({error.strerror})")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="+", type=Path)
    p.add_argument("--blind-sheet", type=Path, help="create a new private CSV file")
    a = p.parse_args()
    records = read_attempts(a.files)
    export_blind_sheet(p, records, a.blind_sheet)
    print(json.dumps(report(records), indent=2))


if __name__ == "__main__":
    main()
