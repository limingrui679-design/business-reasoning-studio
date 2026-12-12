# Do the October examples transfer to later flight schedules?

Keep the two airline pairs and four departure airports chosen in the October 2024 teaching exercise. Apply the same outcome (arrival less than 15 minutes late among completed, non-diverted flights with known outcomes), the same ordering of carriers and the same 50/50 origin mix to the next two calendar months in the 2024 archive. Report all four case-months, including ties and changes of direction. Retain cancelled, diverted and unknown counts separately. The comparison tests the portability of the teaching examples over time. Student learning requires separate learner observations.

Across 58,153 eligible flights, the two contrasts recur in both later months. The size of the American–Southwest reversal changes considerably. Equal weighting puts American 5.42 percentage points ahead in November and 2.51 ahead in December. United remains behind Delta in both months.

| Month | Comparison (first minus second) | Eligible flights | Observed gap (pp) | Equal-origin gap (pp) |
| --- | --- | ---: | ---: | ---: |
| November | American – Southwest | 15,099 | −3.20 | +5.42 |
| November | United – Delta | 14,035 | −3.13 | −3.38 |
| December | American – Southwest | 15,484 | −3.74 | +2.51 |
| December | United – Delta | 13,535 | −1.80 | −1.63 |

Ask learners to predict which parts of the October result might change with a new schedule, then show the later counts during debrief. Keeping the carrier pair, airports and origin weights fixed lets instructors distinguish the ranking from the size of its gap. [Sixteen carrier–origin counts](transfer-month-cells.csv) · [Computed results](transfer-month-results.csv)

The offline check recomputes all four contrasts from the published sufficient statistics. To regenerate the counts from the original files, supply the archive folder or use the fetch option. The program verifies both SHA-256 hashes, classifies flights using the October loader and checks the generated files against the published versions.

```sh
python -m comparisons.transfer_months
python -m comparisons.transfer_months --raw .cache/flight-months --fetch
```

[U.S. Bureau of Transportation Statistics, November archive](https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_11.zip) · [December archive](https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_12.zip)

## January 2025 extension

Apply the same four airport–carrier contrasts to the first subsequent reporting month. The [eight source cells](january-cells.csv) yield 14,698 eligible flights in the eastern comparison and 12,359 in the western comparison. The equal-origin United–Delta difference becomes +1.2421 points, reversing its October–December direction. Sixteen targeted label changes can erase that lead. The calculation keeps the original airport proportions fixed at 50/50.

[Official January BTS archive](https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2025_1.zip) · [Checksum and extraction code](january_cells.py) · [All eight fragility results](../docs/evidence/decision-audit.csv)

```sh
python -m comparisons.january_cells path/to/january.zip > /tmp/january-cells.csv
diff -u comparisons/january-cells.csv /tmp/january-cells.csv
python -m comparisons.outcome_fragility
```
