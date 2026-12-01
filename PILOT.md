# Instructor protocol

**Question.** After a single one-minute activity, can a learner apply a common group mix independently on two unfamiliar tasks? The business use case is comparing operational providers that serve different mixes of requests.

**Assignment.** Each attempt draws independent random bits for the feedback method, order of the two transfer tasks and each task's displayed group order. A worked example uses the pooled department distribution across all six departments. A two-department counterexample changes allocation to A versus F while preserving within-department rates. Both activities allow a slider and show the same source table. The initial diagnosis changes only the short opening explanation. The equal-time arms share a clock that advances while feedback is visible in the foreground. Pause hides the intervention. Untimed attempts are a separate learning option and analysis population.

**Outcomes.** A first response receives up to four numerical points per transfer case: correct observed winner, correct standardized winner, and each of the two standardized percentages rounded to one decimal. The two transfers total eight. Learners have a calculator; the exercise targets weighting decisions. No key or feedback is displayed between the cases. Use the handwritten-explanation rubric below as a separate four-point outcome. High initial confidence or a correct initial choice by itself is insufficient evidence of transfer.

| Criterion per case | 1 point | 0 points |
|---|---|---|
| Composition | Explains how differing weights on the observed within-origin rates affect the combined comparison, and relates that to the new schedule | Merely names “Simpson’s paradox” or repeats the selected airline |
| Scope | Identifies a plausible missing comparison, denominator or operational factor and explains its consequence | Makes a general claim about airline quality without describing the missing evidence |

**Try the protocol.** Invite volunteers, explain the local export and arrange for them to provide a file only if they choose. Keep research consent and participant administration outside the exercise. The app saves no names. Respondents can download partial and complete records. Store any real exports outside the public repository. Multiple snapshots of one attempt are deduplicated. A fresh attempt is a new random ID, so the teacher should set a one-attempt convention for the pilot. Keep a separate consented assignment count when estimating attendance or attrition: learner-selected exports alone do not identify all starters.

```sh
python -m tools.pilot /path/to/voluntary/attempt-*.json --blind-sheet /path/to/private/reading.csv
```

Give two readers independent copies of the blinded sheet. Resolve criterion-level disagreements after recording both first judgements. Report the numerator and denominator for agreement and the distribution of missing responses. The summary reports the available completion count and mean numerical score by condition and mode. For a comparative study, prespecify the timed-arm difference, uncertainty interval, handling of incomplete cases and sample size before recruitment. Scores among volunteer completers alone are descriptive.

No learner recruitment or learning-gain estimate is included in the release. Automated test responses exercise application behaviour.
