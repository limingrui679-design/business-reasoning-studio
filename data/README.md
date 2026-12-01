# Count provenance

**Admissions.** R's `UCBAdmissions` table records 4,526 graduate applications to six Berkeley departments in 1973. The 24 cells are admissions/rejections by the two historical categories and department. The source table preserves its original binary categories. The lesson compares observed totals and direct standardization to the pooled department distribution. Six department rates by group do not identify a causal effect of applicant sex. [R dataset and underlying article](https://stat.ethz.ch/R-manual/R-devel/library/datasets/html/UCBAdmissions.html) · [Pinned source counts](https://github.com/wch/r-source/blob/23d48263454c328c01d435eed400f04598263013/src/library/datasets/data/UCBAdmissions.R)

**Airlines.** Use October 2024 Reporting Carrier On-Time Performance from the U.S. Bureau of Transportation Statistics. Classify each scheduled row once, in the order cancelled, diverted, eligible on-time/late, missing. Eligible flights must have arrival delay and the corresponding 15-minute indicator, with matching classifications. Arrivals under 15 minutes late count as on time. Origin is the departure airport. Each observation is one reporting-carrier flight. [Publisher's table](https://www.transtats.bts.gov/DL_SelectFields.aspx?QO_fu146_anzr=&gnoyr_VQ=FGJ) · [Original October ZIP](https://www.transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2024_10.zip)

The source archive and pinned admissions file are validated by SHA-256 in `tools/data.py`. `flights.csv` contains all 1,557 observed carrier–origin cells, including attrition; `admissions.csv` contains counts by department and group. The public archive contains 615,497 flights. No passenger, applicant or learner microdata is redistributed. The MIT license covers the software and authored learning materials. Original publishers retain their respective notices.

```sh
python -m tools.data --fetch --projection .cache/rebuilt --output .cache/cases.json
cmp data/flights.csv .cache/rebuilt/flights.csv
cmp data/admissions.csv .cache/rebuilt/admissions.csv
cmp docs/cases.json .cache/cases.json
make reproduce
```

The seven carriers in the teaching-case search were AA, AS, B6, DL, F9, UA and WN. `tools/catalog.py` uses exact integer cross-products to count agreement between the crude and 50/50 rankings. Paired examples were selected after exploring this universe for nearly equal absolute crude gaps with different standardized decisions. Differences in route, season and cancellation profiles remain relevant to any real airline decision.
