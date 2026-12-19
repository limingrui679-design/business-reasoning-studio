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

Choose a new filename in an existing private folder for each `--blind-sheet` export. Both the lesson and follow-up commands refuse an occupied path, including a symbolic link. If two exports request the same name, only one can create it. On POSIX systems, only the owner has read and write permissions by default.

Give two readers independent copies of the blinded sheet. Each enters 0, 1, or a blank for each criterion on every available explanation. Keep both original ratings before discussing disagreements. The first command above describes the returned records and supports both timed and self-paced sessions.

## Compare the two timed activities

Before enrolment, choose a closing date or a recruitment target and record it. Register volunteers before they see their assigned activity. Use one timed attempt per learner. At the **initial judgement** screen, have each consenting participant choose **Save a copy of my answers** once, before answering. Keep these initial files in a private assignments folder, including starters who later leave. At the end, collect the voluntary full or partial exports in a different private outcomes folder. Give each export its own filename if the operating system prompts about a duplicate. The same attempt ID links snapshots. Closing the roster before analysing outcomes preserves the denominator for the comparison.

```sh
python -m tools.study --assignments private-attempts/assignments --outcomes private-attempts/outcomes
# After both readers have returned their independently scored sheets:
python -m tools.study --assignments private-attempts/assignments --outcomes private-attempts/outcomes --readers private-attempts/reader1.csv private-attempts/reader2.csv
```

The primary comparison is the worked-example mean minus the counterexample mean on the eight-point transfer score, across all registered timed attempts. Each learner contributes one total across both cases. For every unobserved case the program allows zero to four points and retains points from submitted cases. It returns the smallest and largest between-arm difference compatible with the observed scores. These bounds quantify uncertainty from missing responses. With complete responses the bounds coincide at the observed difference.

With both arms represented and every timed outcome observed, the report also tests the sharp null that the assignment leaves every learner's score unchanged. It conditions on the realized arm sizes and uses the absolute difference in mean scores. Up to 100,000 distinct allocations are enumerated, counting tied scores with their proper multiplicities. For larger samples, 9,999 random reallocations use a fixed seed and the plus-one correction. The p-value describes assignment uncertainty within the enrolled group. Recruitment and attendance determine which learners that group represents.

For each written criterion the optional reader report gives the four possible pairs of ratings, the number of matched judgements, exact agreement and the number of missing pairs. A blank stays missing. An empty outcomes folder yields the full missing-score range if both arms were assigned. When only one activity was assigned the difference is undefined.

No learner recruitment or learning-gain estimate is included in the release. Automated test responses exercise application behaviour.

## Return two to seven days later

Before recruitment, choose a closing date and the number of volunteers you can follow. Register only consenting participants, save the original timed assignment at the diagnostic screen, and invite the entire registered group to the same follow-up window. Close each person's window seven days after the original lesson ends. Plan for the last window to close before producing a final report.

1. At the end of the first lesson, the learner downloads the completed lesson JSON. Ask them to keep a copy for their return visit. Store voluntarily returned original exports separately from original assignments.
2. Between 48 and 168 hours later, the learner opens the [follow-up](https://limingrui679-design.github.io/business-reasoning-studio/followup.html) and selects their own completed lesson file. The browser reads it locally. Provide the follow-up link directly; reserve the instructor materials and key until the collection has closed.
3. The learner works alone, can use a calculator and records whether they previously saw the case or used other help. At the end they may return the new file privately. Each consenting person has one original attempt and one follow-up. Copies with identical responses are deduplicated; the analyser reports conflicting exports for resolution.
4. Run the command below on the original timed roster. The follow-up has four quantitative points (observed winner, target-mix winner, two percentages) and two separately hand-rated written criteria. The output reports response coverage, numbers of late and assisted/previously-seen returns and the range of possible four-point mean scores across everyone assigned. Late and assisted counts can overlap. Both endpoints of the 48–168-hour window count; timestamps come from the learner's device. Blinded scoring sheets contain eligible first answers and a pseudonymous code. Keep real files in private storage.

```sh
python -m tools.followup --assignments private-attempts/assignments --lessons private-attempts/outcomes --followups private-attempts/followups --blind-sheet private-attempts/followup-reader.csv
```

Give each reader a separate copy, use the [bank-case rubric](comparisons/bank-transfer/README.md), then rerun with `--readers private-attempts/reader1.csv private-attempts/reader2.csv` in place of `--blind-sheet`. The paired rating counts include missing judgements. The quantitative comparison is worked example minus counterexample. Only a complete independent return from everyone in both arms enables its randomization test. Original self-paced practice is separate. A delayed score describes performance on one new task after the lesson and debrief; measuring improvement against no instruction would require a suitable control group.
