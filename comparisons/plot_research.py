"""Render the public figure from the committed results with matplotlib."""

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

bg, ink, acc, aux = ("#f8f5ff", "#2b2241", "#6346a5", "#197968")
with Path(__file__).with_name("mix-tolerance.csv").open() as fp:
    rows = list(csv.DictReader(fp))
plt.rcParams.update(
    {
        "font.size": 12,
        "font.family": "DejaVu Sans",
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
    }
)
fig, ax = plt.subplots(figsize=(10.5, 4.05), facecolor=bg)
fig.subplots_adjust(left=0.13, right=0.95, top=0.77, bottom=0.2)
ax.set_facecolor(bg)
fig.text(
    0.055,
    0.92,
    "October 2024 · Two airport pairs".upper(),
    fontsize=10,
    fontweight="bold",
    color=acc,
)
fig.text(
    0.055,
    0.83,
    "Range of the first airline’s on-time advantage",
    fontsize=20,
    fontweight="bold",
)
ax.spines[:].set_visible(False)
for case, c, l in [
    ("east", acc, "AA minus WN · CLT/MCO"),
    ("west", aux, "UA minus DL · SFO/ORD"),
]:
    data = [r for r in rows if r["case"] == case and r["month"] == "2024-10"]
    x = [float(r["share_tolerance_pp"]) for r in data]
    lo = [float(r["lower_gap_pp"]) for r in data]
    hi = [float(r["upper_gap_pp"]) for r in data]
    ax.fill_between(x, lo, hi, color=c, alpha=0.17)
    ax.plot(x, hi, color=c, label=l)
    ax.plot(x, lo, color=c)
ax.axhline(0, c=ink, lw=0.9, ls="--")
ax.set_ylabel("Gap (pp)")
ax.set_xlabel("Allowed deviation per airline from 50/50 (percentage points)")
ax.legend(frameon=False, loc="upper left", fontsize=9)
fig.savefig(
    Path(__file__).resolve().parents[1] / "docs/evidence/comparison.png",
    dpi=125,
    facecolor=bg,
)
plt.close(fig)
