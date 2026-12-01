"""Compare the browser scoring key with a saturated, frequency-weighted statsmodels fit."""

import json
import subprocess
from pathlib import Path

import numpy as np
from statsmodels.regression.linear_model import WLS


def measure():
    cases = json.loads(Path("docs/cases.json").read_text())
    rows = []
    code = """import {key} from './docs/engine.js'; import{readFileSync}from'node:fs';
const c=JSON.parse(readFileSync('docs/cases.json'));console.log(JSON.stringify([c.training,...c.transfer].map(key)));"""
    browser = json.loads(
        subprocess.check_output(["node", "--input-type=module", "-e", code], text=True)
    )
    for item, answer in zip(
        [cases["training"], *cases["transfer"]], browser, strict=True
    ):
        n = len(item["strata"]) * 2
        design = []
        outcome = []
        weights = []
        for k, (s, total) in enumerate(
            cell for group in item["cells"] for cell in group
        ):
            for label, count in ((1, s), (0, total - s)):
                design.append(np.eye(n)[k])
                outcome.append(label)
                weights.append(count)
        rates = (
            WLS(outcome, design, weights=weights)
            .fit()
            .predict(np.eye(n))
            .reshape(2, -1)
        )
        for i, group in enumerate(item["groups"]):
            group_n = sum(j[1] for j in item["cells"][i])
            estimate = 100 * rates[i].mean()
            gap = abs(estimate - answer["percentages"][i])
            if gap > 1e-9:
                raise ValueError((item["id"], group, gap))
            rows.append(
                [
                    item["id"],
                    group,
                    group_n,
                    len(item["strata"]),
                    round(answer["percentages"][i], 6),
                    round(estimate, 6),
                ]
            )
    return [
        "case",
        "group",
        "observed_records",
        "strata",
        "browser_equal_mix_pct",
        "statsmodels_equal_mix_pct",
    ], rows


if __name__ == "__main__":
    import csv
    import sys

    columns, records = measure()
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(columns)
    output.writerows(records)
