"""Minimum recorded on-time/late labels that would have to change to erase an equal-origin ranking."""

import csv
import math
import sys
from fractions import Fraction

from .mix_tolerance import PAIRS, ROOT


def measure():
    cells = {}
    for path in [
        ROOT / "data/flights.csv",
        ROOT / "comparisons/transfer-month-cells.csv",
        ROOT / "comparisons/january-cells.csv",
    ]:
        with path.open() as f:
            for r in csv.DictReader(f):
                cells[r.get("month", "2024-10"), r["carrier"], r["origin"]] = [
                    int(r["on_time"]),
                    int(r["late"]),
                ]
    for month in ("2024-10", "2024-11", "2024-12", "2025-01"):
        for case, a, b, first, second in PAIRS:
            records = [
                (c, o, *cells[month, c, o]) for c in (a, b) for o in (first, second)
            ]
            gap = sum(
                Fraction(on if c == a else -on, 2 * (on + late))
                for c, o, on, late in records
            )
            parts = []
            for c, o, on, late in records:
                decrease = (gap > 0) == (c == a)
                parts.append(
                    (
                        Fraction(1, 2 * (on + late)),
                        on if decrease else late,
                        c,
                        o,
                        "on-time to late" if decrease else "late to on-time",
                    )
                )
            # Every edit has the same unit cost; consuming largest impacts first is exact.
            residual = abs(gap)
            flips = 0
            first_action = ""
            for impact, capacity, c, o, direction in sorted(parts, reverse=True):
                used = min(capacity, math.ceil(residual / impact))
                if used and not first_action:
                    first_action = f"{c} at {o}: {direction}"
                if used and used * impact >= residual:
                    assert (used - 1) * impact < residual
                residual -= used * impact
                flips += used
                if residual <= 0:
                    break
            assert residual <= 0
            eligible = sum(on + late for _, _, on, late in records)
            yield {
                "scenario": f"{month} / {a} vs {b}",
                "gap_pp": f"{100 * float(gap):.4f}",
                "completed": eligible,
                "min_changes": flips,
                "changes_per_1000": f"{1000 * flips / eligible:.4f}",
                "first_change": first_action,
            }


if __name__ == "__main__":
    rows = list(measure())
    out = csv.DictWriter(sys.stdout, rows[0], lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
