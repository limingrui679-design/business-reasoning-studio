# Reference comparison

The actual JavaScript scoring key is invoked with Node. A separately fitted statsmodels saturated weighted model estimates the same department- or airport-specific means from binomial counts and standardizes each group to an equal mix.

[Measured comparison](results.csv) · [Implementation](benchmark.py)

## Result

All six group percentages across the three cases agree within one billionth of a percentage point. In the two airline cases the unadjusted gaps are almost identical, whereas the equal-mix gaps are +4.75 and −3.46 percentage points.

The instructor companion now exposes both the counterexample and the reversal with a quantified answer key. It can be used after the learner submits the unaided response. The timed lesson keeps these case answers out of its task flow.

## Reproduce

The weighted model verifies the arithmetic used by the rubric. Learner transfer and treatment effects require learner response data under the registered pilot.

Install the reference environment with `python -m pip install -r comparisons/requirements.txt`. From the repository root, run `python -m comparisons.check`. The command recomputes every row of the public comparison.

Open the [instructor comparison](https://limingrui679-design.github.io/business-reasoning-studio/evidence/) after the unaided transfer task. Both models standardize to equal stratum weights.

[Upstream project](https://github.com/statsmodels/statsmodels) · [Upstream source snapshot inspected](https://github.com/statsmodels/statsmodels/tree/c16ae948c5e9ba662471aee18ca12bc56a7c9280)

### Where did the on-time gap come from?

Rebuild the [published results](mix-decomposition.csv) from the repository root.

```sh
node comparisons/mix.mjs
```
