"""Rebuild public count tables and the two preselected teaching contrasts using official source bytes."""

import argparse
import csv
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "UCBAdmissions.R": (
        "https://raw.githubusercontent.com/wch/r-source/23d48263454c328c01d435eed400f04598263013/src/library/datasets/data/UCBAdmissions.R",
        "86a5801b122ec1f172098303de35c9df9a8c4c09f2f81dc9f03bfafdde102d5e",
    ),
    "2024-10.zip": (
        "https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_10.zip",
        "a417136d6c1663736437dfeeacefa5b93b82e9db322c863c2f57b19bdd3f04fb",
    ),
}
for month, sha in {
    "11": "26b6e89e7c1f66163a412380c743c648eb470a9017074de4efbd209f1e09860a",
    "12": "a324577aa76d1f0aa36239f8010b6b5270fea0ff5ac846177753b76a42c5d01c",
}.items():
    SOURCES[f"2024-{month}.zip"] = (
        f"https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_{month}.zip",
        sha,
    )
CASES = [
    (
        "east",
        ["American", "Southwest"],
        ["AA", "WN"],
        ["CLT", "MCO"],
        ["Charlotte", "Orlando"],
    ),
    (
        "west",
        ["United", "Delta"],
        ["UA", "DL"],
        ["SFO", "ORD"],
        ["San Francisco", "Chicago O’Hare"],
    ),
]
COLUMNS = [
    "carrier",
    "origin",
    "scheduled",
    "on_time",
    "late",
    "cancelled",
    "diverted",
    "unknown",
]


def checked(folder, name, fetch):
    path = folder / name
    url, wanted = SOURCES[name]
    if fetch and not path.exists():
        folder.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(
            urllib.request.Request(
                url, headers={"User-Agent": "BusinessReasoningStudio/1.0"}
            ),
            timeout=120,
        ) as response:
            body = response.read()
        if hashlib.sha256(body).hexdigest() != wanted:
            raise ValueError(f"source changed: {name}")
        path.write_bytes(body)
    if hashlib.sha256(path.read_bytes()).hexdigest() != wanted:
        raise ValueError(f"source checksum: {name}")
    return path


def projections(ucb, bts, out):
    out.mkdir(parents=True, exist_ok=True)
    values = [
        int(v)
        for v in re.search(r"array\(c\((.*?)\),\s*dim", ucb.read_text(), re.DOTALL)[1]
        .replace("\n", "")
        .split(",")
    ]
    assert len(values) == 24
    with (out / "admissions.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["department", "group", "admitted", "rejected"])
        for i, dept in enumerate("ABCDEF"):
            for j, group in enumerate(["Men", "Women"]):
                k = i * 4 + j * 2
                w.writerow([dept, group, values[k], values[k + 1]])
    cube = flight_counts(bts, "2024-10")
    with (out / "flights.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(COLUMNS)
        for (carrier, airport), counts in sorted(cube.items()):
            w.writerow([carrier, airport, *(counts[k] for k in COLUMNS[2:])])


def flight_counts(bts, month):
    cube = defaultdict(Counter)
    with zipfile.ZipFile(bts) as z:
        (member,) = [n for n in z.namelist() if n.endswith(".csv")]
        with z.open(member) as data:
            for row in csv.DictReader(io.TextIOWrapper(data, encoding="utf-8-sig")):
                if not row["FlightDate"].startswith(month + "-"):
                    raise ValueError("unexpected flight month")
                c = cube[(row["Reporting_Airline"], row["Origin"])]
                c["scheduled"] += 1
                if float(row["Cancelled"] or 0):
                    status = "cancelled"
                elif float(row["Diverted"] or 0):
                    status = "diverted"
                elif row["ArrDelay"] and row["ArrDel15"]:
                    delayed = float(row["ArrDelay"]) >= 15
                    if delayed != bool(int(float(row["ArrDel15"]))):
                        raise ValueError("inconsistent arrival flag")
                    status = "late" if delayed else "on_time"
                else:
                    status = "unknown"
                c[status] += 1
    return cube


def make_cases(source):
    admissions = list(
        csv.DictReader((source / "admissions.csv").read_text().splitlines())
    )
    flights = {
        (r["carrier"], r["origin"]): r
        for r in csv.DictReader((source / "flights.csv").read_text().splitlines())
    }
    training = {
        "id": "berkeley",
        "groups": ["Men", "Women"],
        "strata": list("ABCDEF"),
        "cells": [],
    }
    for group in training["groups"]:
        items = [r for r in admissions if r["group"] == group]
        training["cells"].append(
            [
                [int(r["admitted"]), int(r["admitted"]) + int(r["rejected"])]
                for r in items
            ]
        )
    transfer = []
    for name, labels, keys, airports, places in CASES:
        cells, attrition = [], []
        for key in keys:
            rows = [flights[key, airport] for airport in airports]
            cells.append(
                [[int(r["on_time"]), int(r["on_time"]) + int(r["late"])] for r in rows]
            )
            attrition.append(
                [
                    {k: int(r[k]) for k in ("cancelled", "diverted", "unknown")}
                    for r in rows
                ]
            )
        transfer.append(
            {
                "id": name,
                "groups": labels,
                "strata": places,
                "airports": airports,
                "cells": cells,
                "excluded": attrition,
            }
        )
    return {"version": 1, "training": training, "transfer": transfer}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path)
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--projection", type=Path, default=ROOT / "data")
    p.add_argument("--output", type=Path, default=ROOT / "docs/cases.json")
    a = p.parse_args()
    if a.raw or a.fetch:
        folder = a.raw or ROOT / ".cache"
        projections(
            checked(folder, "UCBAdmissions.R", a.fetch),
            checked(folder, "2024-10.zip", a.fetch),
            a.projection,
        )
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(
        json.dumps(make_cases(a.projection), indent=2, ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
