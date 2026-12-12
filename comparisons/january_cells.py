"""Project the next calendar month onto the fixed October teaching cohorts."""

import csv
import hashlib
import io
import sys
from pathlib import Path

from tools.data import CASES, COLUMNS, flight_counts

SOURCE = "https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2025_1.zip"
DIGEST = "868387dcedaef1b8d8392e608e642219fde50d594c3cf2094aec858167629ccf"


def project(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("January 2025 archive checksum differs")
    table = flight_counts(archive, "2025-01")
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["month", *COLUMNS])
    for _, _, carriers, airports, _ in CASES:
        for c in carriers:
            for a in airports:
                cell = table[c, a]
                assert cell["scheduled"] == sum(cell[k] for k in COLUMNS[3:])
                w.writerow(["2025-01", c, a, *(cell[k] for k in COLUMNS[2:])])
    return out.getvalue()


if __name__ == "__main__":
    print(project(Path(sys.argv[1])), end="")
