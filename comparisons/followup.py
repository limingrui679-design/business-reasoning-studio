"""Verify the banking first-attempt question and, optionally, reconstruct its four cells."""

import argparse
import csv
import hashlib
import io
import json
import math
from fractions import Fraction
from pathlib import Path
from urllib.request import Request, urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "comparisons" / "bank-transfer"
GROUPS = ("cellular", "telephone")
PRIOR = ("no", "yes")
STRATA = ("No earlier campaign contact", "Earlier campaign contact")
SCHEDULE = (Fraction(4, 5), Fraction(1, 5))


def read_counts(path):
    counts = {}
    with path.open(encoding="utf8", newline="") as file:
        for row in csv.DictReader(file):
            k = row["last_contact"], row["contacted_before_campaign"]
            wins, size = int(row["subscribed"]), int(row["total"])
            if k in counts or size <= 0 or not 0 <= wins <= size:
                raise ValueError(f"Invalid or repeated cell {k}")
            counts[k] = (wins, size)
    if set(counts) != {(g, p) for g in GROUPS for p in PRIOR}:
        raise ValueError("The four campaign cells must be present exactly once")
    return counts


def aggregate(source):
    counts = {(g, p): [0, 0] for g in GROUPS for p in PRIOR}
    records = subscribed = excluded = 0
    reader = csv.DictReader(
        io.StringIO(source.decode("utf8"), newline=""), delimiter=";"
    )
    required = {"contact", "previous", "y"}
    if not required.issubset(reader.fieldnames or []):
        raise ValueError("Missing source fields")
    for row in reader:
        records += 1
        contact, previous, target = row["contact"], int(row["previous"]), row["y"]
        if target not in ("yes", "no") or previous < 0:
            raise ValueError("Invalid subscription outcome or previous-contact count")
        subscribed += target == "yes"
        if contact == "unknown":
            excluded += 1
            continue
        if contact not in GROUPS:
            raise ValueError(f"Unrecognised contact type: {contact!r}")
        cell = counts[contact, "yes" if previous else "no"]
        cell[0] += target == "yes"
        cell[1] += 1
    return {k: tuple(v) for k, v in counts.items()}, (records, subscribed, excluded)


def check_hash(blob, digest):
    if hashlib.sha256(blob).hexdigest() != digest:
        raise ValueError("Source checksum mismatch")
    return blob


def published_scores(counts):
    raw, standard = [], []
    for g in GROUPS:
        first, returning = (counts[g, p] for p in PRIOR)
        raw.append(Fraction(first[0] + returning[0], first[1] + returning[1]))
        standard.append(
            SCHEDULE[0] * Fraction(*first) + SCHEDULE[1] * Fraction(*returning)
        )
    return raw, standard


def winner(rates):
    if rates[0] == rates[1]:
        return "tie"
    return GROUPS[0 if rates[0] > rates[1] else 1].title()


def verify_published(case, key, counts, source):
    groups = [g.title() for g in GROUPS]
    fact_pairs = [[list(counts[g, p]) for p in PRIOR] for g in GROUPS]
    if (
        case["groups"] != groups
        or tuple(case["strata"]) != STRATA
        or case["cells"] != fact_pairs
        or case["id"] != source["case_id"]
        or case["sourceUrl"] != source["source"]
        or tuple(Fraction(str(w)) for w in case["weights"]) != SCHEDULE
    ):
        raise ValueError("The released question differs from the reference design")
    raw, adjusted = published_scores(counts)
    if key["raw"] != winner(raw) or key["adjusted"] != winner(adjusted):
        raise ValueError("Incorrect answer-key ranking")
    if len(key["percentages"]) != 2 or any(
        not math.isclose(v, float(100 * expected), rel_tol=0.0, abs_tol=1e-10)
        for v, expected in zip(key["percentages"], adjusted)
    ):
        raise ValueError("Incorrect answer-key percentages")
    return raw, adjusted


def verify_archive(blob, source, published):
    check_hash(blob, source["archive_sha256"])
    with ZipFile(io.BytesIO(blob)) as master:
        inner = master.read(source["archive_member"])
    with ZipFile(io.BytesIO(inner)) as release:
        content = check_hash(release.read(source["member"]), source["member_sha256"])
    counts, totals = aggregate(content)
    expected = tuple(
        source[k]
        for k in ("all_records", "subscribed", "unknown_contact_type_excluded")
    )
    if counts != published or totals != expected:
        raise ValueError("Raw records do not reproduce the released counts")
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument(
        "--raw", type=Path, help="Verify a downloaded UCI bank+marketing.zip"
    )
    inputs.add_argument(
        "--fetch", action="store_true", help="Retrieve the original release from UCI"
    )
    args = parser.parse_args()
    source = json.loads((DATA / "source.json").read_text())
    counts = read_counts(DATA / "cells.csv")
    case = json.loads((ROOT / "docs/followup-case.json").read_text())
    key = json.loads((ROOT / "comparisons/followup-key.json").read_text())
    raw, adjusted = verify_published(case, key, counts, source)
    if args.raw or args.fetch:
        if args.raw:
            blob = args.raw.read_bytes()
        else:
            req = Request(
                source["release_url"],
                headers={"User-Agent": "BusinessReasoningStudio/1.0"},
            )
            with urlopen(req, timeout=60) as resp:
                blob = resp.read()
        records, subscribed, excluded = verify_archive(blob, source, counts)
        print(
            f"Rebuilt four cells from {records:,} records; {subscribed:,} subscriptions; {excluded} unknown-contact exclusions."
        )
    print("Crude and scenario-standardized subscription percentages:")
    for group, pooled, planned in zip(GROUPS, raw, adjusted):
        print(f"{group}: {float(100 * pooled):.4f}%, {float(100 * planned):.4f}%")


if __name__ == "__main__":
    main()
