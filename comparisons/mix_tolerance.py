"""Sharp bounds when two airlines' airport shares can each drift from a common target."""

import csv
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAIRS = (("east", "AA", "WN", "CLT", "MCO"), ("west", "UA", "DL", "SFO", "ORD"))


def gap_bounds(first, second, tolerance):
    # Independent perturbations of the two mixture weights, centred at 50:50.
    if not 0 <= tolerance <= Fraction(1, 2):
        raise ValueError("weights must lie within the unit interval")
    midpoint = (sum(first) - sum(second)) / 2
    width = tolerance * (abs(first[0] - first[1]) + abs(second[0] - second[1]))
    return midpoint - width, midpoint + width


def measure():
    cells = {}
    for path in (
        ROOT / "data/flights.csv",
        ROOT / "comparisons/transfer-month-cells.csv",
    ):
        with path.open() as f:
            for r in csv.DictReader(f):
                denom = int(r["on_time"]) + int(r["late"])
                if denom:
                    cells[r.get("month", "2024-10"), r["carrier"], r["origin"]] = (
                        Fraction(int(r["on_time"]), denom)
                    )
    for month in ("2024-10", "2024-11", "2024-12"):
        for name, a, b, f, s in PAIRS:
            rates = lambda carrier: (cells[month, carrier, f], cells[month, carrier, s])
            for pct in (0, 5, 10, 15, 25, 50):
                lo, hi = gap_bounds(rates(a), rates(b), Fraction(pct, 100))
                yield dict(
                    month=month,
                    case=name,
                    share_tolerance_pp=pct,
                    lower_gap_pp=f"{100 * float(lo):.4f}",
                    upper_gap_pp=f"{100 * float(hi):.4f}",
                    direction="first" if lo > 0 else "second" if hi < 0 else "depends",
                )


if __name__ == "__main__":
    rows = list(measure())
    w = csv.DictWriter(sys.stdout, rows[0], lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
