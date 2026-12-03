# Business Reasoning Studio

[Open the interactive exercise](https://limingrui679-design.github.io/business-reasoning-studio/) · [Instructor guide](docs/guide.html) · [Case comparison](https://limingrui679-design.github.io/business-reasoning-studio/evidence/) · [Pilot and scoring protocol](PILOT.md)

An operations analyst comparing suppliers can reach a different conclusion once the suppliers face the same mix of work. This English-language lesson lets learners investigate that problem for themselves. First they interpret historical graduate admissions. Then two airline comparisons test whether they can carry the idea into another setting when the hints are removed.

**The two transfer cases start with almost the same observed gap.** Across Charlotte and Orlando, American trailed Southwest by 3.64 percentage points among completed flights. With the same 50/50 origin mix, American led by 4.75 points. Across San Francisco and Chicago O’Hare, United trailed Delta by 3.55 points, and still trailed by 3.46 after standardization. A learner who always reverses a ranking gets only one of the two decisions right.

| Held-out teaching case | Eligible completed flights | Observed rate, first / second | Same origin mix, first / second |
|---|---:|---|---|
| American / Southwest | 15,931 | 82.60% / 86.24% | 85.87% / 81.11% |
| United / Delta | 15,532 | 87.31% / 90.86% | 87.39% / 90.84% |

## What the learner does

1. Interpret a gap in 4,526 applications to six Berkeley departments in 1973. The first judgement and explanation determine which misconception the feedback initially addresses.
2. Explore one of two randomly allocated activities. A worked example gradually replaces each group's department shares with pooled weights. A counterexample changes the department mix while holding within-department admission rates fixed. Timed mode gives both activities 60 active seconds. Learners can pause with the content covered or choose self-paced practice.
3. Compare completed-flight rates in two new airport pairs. Case order and displayed airline order are counterbalanced. First responses to both cases are saved before either answer key appears. Numerical and written reasoning are scored separately.
4. Review the effect of including every scheduled departure in the denominator. Download an anonymous attempt locally if desired.

## Evidence behind the lesson

All 615,497 October 2024 U.S. reporting-carrier rows were accounted for, including 6,284 cancellations and 699 diversions. Among 12,741 eligible two-airline, two-origin comparisons across seven carriers with at least 150 completed flights in each cell, 1,160 reverse direction under a 50/50 origin standard. The selected pair differs by only 0.086 points in its initial gap. This selection makes the instructional contrast deliberate. The public evidence describes the tasks and the calculation; learning outcomes require volunteer responses. [Source definitions and reproduction](data/README.md) · [Exact arithmetic audit](data/audit.json) · [Comparison universe](data/catalog.json)

Instructors can compare the two feedback activities using a roster saved before the first response. The pilot analysis retains the points earned on unfinished attempts, calculates how much missing work could change the comparison, and checks agreement between two blinded readers. [Timed pilot analysis](PILOT.md#compare-the-two-timed-activities)

Both October ranking patterns recurred on 58,153 eligible November and December flights at the same airports. The equal-mix lead for American over Southwest was 5.42 points in November and 2.51 in December. [Later-month results and source counts](comparisons/TRANSFER_MONTHS.md)

## Where did the on-time gap come from?

In the teaching guide, instructors can give both airlines the same airport mix and move the share from 0% to 100%. A symmetric decomposition splits the observed gap into within-airport performance and airport composition. Both components add back to the observed percentage-point difference.

In 15,931 Charlotte and Orlando flights, American trailed Southwest by 3.64 points overall. Airport composition contributed −8.33 points and within-airport rates contributed +4.69. American led at every common mix, by 2.83–6.67 points. In the separate 15,532-flight western case the ranking held throughout. The interactive is on the instructor page, separate from timed student responses. [Open the teaching guide](https://limingrui679-design.github.io/business-reasoning-studio/guide.html#origin-mix) · [Two-case decomposition](comparisons/mix-decomposition.csv)

## A follow-up in another domain

Between two and seven days after finishing the lesson, learners can return with their completed export to analyse a bank marketing campaign. The case changes the domain, denominator and target mix. It asks for a first independent decision before any answer key appears. The analysis links returns to the original timed roster and keeps non-returns visible. The new case is based on 41,188 published campaign records. These records supply the task data. Learner evidence comes from voluntary follow-up exports. [Open the follow-up](https://limingrui679-design.github.io/business-reasoning-studio/followup.html) · [Run a pilot](PILOT.md#return-two-to-seven-days-later) · [Source and scoring rubric](comparisons/bank-transfer/README.md)

## Run or verify

For the verification scripts use Python 3.10 or later and Node 22 or 24. Serve the static lesson with `python3 -m http.server 8000 --directory docs` and open `http://localhost:8000`. No account, API key, installation or server-side response collection is required for the hosted lesson.

```sh
npm ci
make verify
make reproduce
npx playwright install chromium
npm run ui
```

The browser checks exercise the timed transition, mobile layout, keyboard navigation, persistence, download and WCAG A/AA automated assertions. A Python implementation derives the two keys independently with rational arithmetic. [Internal release checks](QUALITY.md)
