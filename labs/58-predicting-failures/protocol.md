# Lab 58 protocol: predicting run failures before implement

**Pre-registered 2026-11-30, before any prediction is recorded.** This file is fixed once the factory starts recording predictions. Any change after that is a new version with its own date. Issue: [#58](https://github.com/shannonlowder/agent-fleet-factory/issues/58). Chapters: 11, 9 and 8. Related: #57 (size features), #56 (why missed predictions failed).

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. **Build status:** the recording half is the factory's own measurement work. The analysis is to be filed when its lab queue has room.

## Question

Can a factory predict, before an agent starts implementing, which runs will fail? How much better than the base rate does it get, from heuristics to a fitted decision model? The author (2026-11-24): "it would be interesting to start recording prediction values and then compare to actual outcomes", and **not** to split on them yet. This lab only measures; no prediction changes what the factory does.

## Data

- **Every factory run that reaches the end of planning, in production:** a predicted success probability and its features, recorded **before** implement starts.
- **The features:**
  - task-size proxies: planned files, planned changed lines, planned edits, acceptance-criteria count;
  - prior attempts on the issue, and their typed failure reasons;
  - the repository;
  - the planning and implement models;
  - whether the graph was read from the cache.
- **The outcome:** **merged and survived**, meaning the run's PR merged and no escape named it for 14 days (the factory's `forgejo_pr_survived` grade). Anything else is a failure, including a merge that's later reverted or fixed. A run whose 14 days haven't passed is **pending**, and is left out until they have.
- **The window:** at least 4 test weeks, after at least 2 weeks of training data, and at least 200 graded runs in the test weeks.

## Predictors

- **Base rate:** the training weeks' success share, the same for every run.
- **v1, heuristics:** a fixed formula written into `labs/58-predicting-failures/heuristics.yaml` and committed before any recording. It starts from the base rate and adjusts for size and prior failures, with every coefficient set by hand and stated.
- **v2, decision model:** a logistic regression on the features above. It's fitted on rolling origins: for each test week, it's trained on all earlier weeks only. It's never tested on a week it was trained on.

## Measures

Per predictor, over the test weeks:

- **Brier score,** and its difference from the base rate's.
- **A reliability table:** predicted against observed success, in 10% bins, with the counts.
- **The share of failures predicted** (p < 0.5), and the false-alarm rate (successes predicted to fail).
- **v2's coefficients per test week,** and whether each feature's sign holds across weeks.

## Intended outcome (checkable)

A report in `labs/58-predicting-failures/results-<date>.md` gives the measures for all three predictors.

**Graded:**
- `achieved` when the test weeks contain at least 200 graded runs and every predictor has a Brier score and a reliability table;
- `not_achieved` if the factory records predictions for 8 weeks and still has fewer than 200 graded test runs;
- `unknown` until then.

## What would change the book

- **If v2 beats the base rate by a margin that holds week to week,** chapter 9 gives the threshold at which splitting a task early would pay. The decision to act on it stays the author's.
- **If neither predictor beats the base rate,** chapter 11 says failures can't yet be predicted from plan-time features, and that size alone is not enough.
- **Features whose sign flips across weeks** are reported as unstable, not as signal.
