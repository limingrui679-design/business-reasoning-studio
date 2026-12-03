# Instructor evidence for the deferred banking task

A manager wants to compare last-contact methods for a planned list made up of 80% records with no contact before the current campaign and 20% with earlier campaign contact. The original lesson used admissions and flights. This task requires students to choose denominators in a new context and apply unequal weights. The 80/20 list is part of the question. The four historical counts below come from real campaigns. The observed outcomes concern subscriptions; human performance on this exercise is a separate measurement.

## What is recorded

The UCI Bank Marketing **additional full** file contains 41,188 examples from telephone marketing at a Portuguese bank, ordered from May 2008 through November 2010. The unit here is one released campaign record. The same campaign can involve multiple calls. Each record supplies the last contact communication type (`cellular` or `telephone`), the count of contacts before the current campaign (`previous`) and whether the client subscribed to a term deposit (`y`). No client identifier is required. The extractor retains both recorded contact types and counts exclusions explicitly; the full file has zero records with unknown contact type. [Original data, Moro, Rita and Cortez](https://doi.org/10.24432/C5K306) · [Release and checksums](source.json)

| Last contact | Earlier campaign contact | Subscribers | Records | Subscription rate |
| --- | --- | ---: | ---: | ---: |
| Cellular | No | 2,454 | 20,922 | 11.73% |
| Cellular | Yes | 1,399 | 5,222 | 26.79% |
| Telephone | No | 687 | 14,641 | 4.69% |
| Telephone | Yes | 100 | 403 | 24.81% |

## Worked verification for instructors

The crude cellular rate is 3,853 / 26,144 = 14.74%. The telephone rate is 787 / 15,044 = 5.23%. For the planned schedule the cellular comparison is 0.8 × (2,454 / 20,922) + 0.2 × (1,399 / 5,222) = 14.74%. The corresponding telephone result is 8.72%. At one decimal, report **14.7% and 8.7%**, with cellular leading in both comparisons. The gap changes from 9.51 to 6.02 percentage points. [Released counts](cells.csv) · [Numeric key](../followup-key.json)

Nearly 20.0% of historical cellular records had earlier contact, compared with 2.7% for telephone. People with earlier contacts subscribed more often within both types. Giving telephone the specified 20% share of earlier contacts therefore increases its standardized percentage appreciably. A default 50/50 average gives 19.26% and 14.75%, which answers a different scheduling question.

Examples for written scoring:

- **Composition.** Credit reasoning that connects the different historical shares, the stronger subscription rates among earlier contacts and the smaller gap when both groups receive the planned mix. Naming a statistical paradox alone supplies no such reasoning.
- **Scope.** Credit an identifiable missing comparison and its consequence. For example, clients reached through each channel may differ in their prior interest in a deposit or in campaign month. Changing a particular client's channel could have a different effect from the observed contrast. A randomized channel comparison among clients reachable either way would address that question.

Keep the worked comparison for the debrief after first responses. This is a public exercise. For an independent follow-up, record prior exposure to the task and whether help was used.

## Reproduce the reference calculations

```sh
python -m comparisons.followup
python -m comparisons.followup --fetch
python -m comparisons.followup --raw /path/to/bank-marketing.zip
```

The first command checks the learner-facing table and the answer key against four published counts with exact rational arithmetic. The second and third commands also verify the outer archive and full CSV against pinned SHA-256 hashes, aggregate all 41,188 records, and check every cell and exclusion. Only the derived four-cell summary is redistributed. The underlying Bank Marketing dataset is licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
