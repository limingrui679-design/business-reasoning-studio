"""Reapply the two October teaching contrasts to every prespecified subsequent month."""

import argparse
import csv
import io
from fractions import Fraction
from pathlib import Path

from tools.data import CASES, COLUMNS, ROOT, checked, flight_counts

MONTHS = ("2024-11", "2024-12")
FOLDER = ROOT / "comparisons"
CELL_FILE = FOLDER / "transfer-month-cells.csv"
RESULT_FILE = FOLDER / "transfer-month-results.csv"


def csv_text(header, rows):
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return output.getvalue()


def project(folder, fetch):
    rows = []
    for month in MONTHS:
        cube = flight_counts(checked(folder, month + ".zip", fetch), month)
        for _, _, carriers, airports, _ in CASES:
            for carrier in carriers:
                for origin in airports:
                    cell = cube[carrier, origin]
                    rows.append(
                        [month, carrier, origin, *(cell[k] for k in COLUMNS[2:])]
                    )
    return csv_text(["month", *COLUMNS], rows)


def summarize(projection):
    cells = {}
    for row in csv.DictReader(io.StringIO(projection)):
        key = row["month"], row["carrier"], row["origin"]
        n = {k: int(row[k]) for k in COLUMNS[2:]}
        if (
            key in cells
            or min(n.values()) < 0
            or n["scheduled"] != sum(n[k] for k in COLUMNS[3:])
        ):
            raise ValueError(f"Invalid cell {key}")
        cells[key] = n
    rows = []
    for month in MONTHS:
        for name, _, carriers, airports, _ in CASES:
            raw, shared = [], []
            eligible = 0
            for carrier in carriers:
                counts = [cells.pop((month, carrier, airport)) for airport in airports]
                on_time = [c["on_time"] for c in counts]
                totals = [c["on_time"] + c["late"] for c in counts]
                if min(totals) == 0:
                    raise ValueError(
                        "Shared origin mix requires eligible flights at each origin"
                    )
                raw.append(Fraction(sum(on_time), sum(totals)))
                shared.append(
                    sum(Fraction(a, b) for a, b in zip(on_time, totals, strict=True))
                    / len(totals)
                )
                eligible += sum(totals)
            crude, adjusted = raw[0] - raw[1], shared[0] - shared[1]
            relation = (
                "tie"
                if crude * adjusted == 0
                else ("reversed" if crude * adjusted < 0 else "preserved")
            )
            rows.append(
                [
                    month,
                    name,
                    *carriers,
                    eligible,
                    f"{float(100 * crude):.5f}",
                    f"{float(100 * adjusted):.5f}",
                    relation,
                ]
            )
    if cells:
        raise ValueError("Unexpected case or month")
    return csv_text(
        [
            "month",
            "case",
            "first_carrier",
            "second_carrier",
            "eligible_completed",
            "crude_gap_pp",
            "shared_gap_pp",
            "ranking",
        ],
        rows,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path, help="folder of official BTS archives")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    if (args.write or args.fetch) and not args.raw:
        p.error("--fetch and --write require --raw")
    counts = project(args.raw, args.fetch) if args.raw else CELL_FILE.read_text()
    result = summarize(counts)
    for path, content in [(CELL_FILE, counts), (RESULT_FILE, result)]:
        if args.write:
            path.write_text(content)
        elif content != path.read_text():
            raise SystemExit(f"Mismatch in {path.name}")
    print(result, end="")


if __name__ == "__main__":
    main()
