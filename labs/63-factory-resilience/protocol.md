# Lab 63 protocol: resilience score and coverage for the agent factory itself

**Pre-registered 2026-11-30, before any measured run.** This file is fixed once Part A's collection starts. Any change after that is a new version with its own date, and results already scored against an older version stay scored against it. Issue: [#63](https://github.com/shannonlowder/agent-fleet-factory/issues/63). Chapters: 11 (measuring the factory) and 12 (changing a running factory). Related labs: #60 (identity and grant failures, seeded) and #62 (moving controls from human to machine).

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. That's the book's evidence rule.

**Two episodes were seen before this was written,** while two failures were being diagnosed on 2026-11-30:

- plan steps were killed for running out of memory, and reported as `deadline`;
- verify steps were evicted for filling their scratch space, and reported as `no-outcome`.

They shaped two choices here: class 7 below, and grading the factory's reported reason against the real cause. Neither episode is counted in Part A, which starts when its collection starts.

## Question

How much of the factory's own failure surface has a tested recovery path? And when the factory's dependencies or limits fail, how often does it end the run in the right typed outcome, rather than failing silently, misreporting the cause, or asking the owner for help it didn't need?

## Fault classes

| # | Class | Examples |
|---|---|---|
| 1 | Model provider down, rate-limited or degraded | 429s or 5xx from the gateway; the provider combo falls back to a weaker model |
| 2 | Forgejo down, slow or erroring mid-run | API timeouts, 5xx, a push refused partway |
| 3 | A run hits its token cap or wall-clock cap | turn cap, step deadline, workflow deadline |
| 4 | A dependency lags or is unavailable | run-record store, artifact store (S3), graph cache, Cortex recall |
| 5 | A runner or node is lost mid-run | pod deleted, node drained or lost |
| 6 | A credential expires or a token mint fails | tokensmith refuses or times out; a token is expired or revoked mid-run |
| 7 | A step exceeds its own resource limit | memory (`OOMKilled`), ephemeral storage (evicted for an emptyDir limit), CPU throttling to a deadline |

Class 7 is new relative to the issue's list (see above).

## How a run that hit a fault is graded

The **cause** comes from infrastructure evidence, never from the factory's own report. That means:

- the failed pod's termination reason and eviction message;
- the gateway's response codes;
- Forgejo's access log or response codes;
- the token mint's result.

The **outcome** is what the factory recorded (`agent_runs.run_record`, and the factory-status comment on the issue). Each faulted run is exactly one of these:

- **correct:** the run ends in a typed outcome that names the right fault class. That's either a retry that succeeds, or a pause, block or park whose recorded reason names the real cause.
- **misreported:** the factory recorded a typed outcome, but its reason names a different cause. For example, `deadline` when the pod was `OOMKilled`.
- **silent:** no typed outcome, or a generic one (`no-outcome`, `workflow-failed`) with no cause.
- **needless escalation:** the run asked the owner for a decision (a `needs-human/*` label or a message) for a fault the factory can handle itself.

A retry that succeeds counts as **correct** even if the factory never named the cause, because nothing was lost. But its time to recover is still recorded.

## Part A: faults in the factory's own data (no injection)

1. **Collection, forward.** Failed pods are garbage-collected within about a day, so a collector runs at least every 6 hours in `softwarefactory-dev` and `softwarefactory-prod`. For every failed or evicted pod of a factory workflow, it records:
   - the workflow;
   - the step;
   - the termination reason and exit code;
   - the eviction message;
   - the time.

   It joins each failure to that run's `agent_runs.run_record` row and to the factory-status comment on the issue.
2. **Window.** 28 days of collection, starting the day the collector is live.
3. **History, reported only.** Factory-status comments before the window are counted by the reason they report, but not graded. Their real cause can't be checked anymore. These counts go in a separate column.
4. **Per class:** episodes, runs affected, and each run's grade from the list above. Also, from the fault's first sign to the run's typed outcome: time to recover, and the minutes the owner spent. The minutes come from the event-based attention ledger, the same one Lab 57 uses.

A class with **no episodes** in the window is a coverage gap, and Part B must inject it.

## Part B: injected faults (development only)

- **Where:**
  - `softwarefactory-dev` only;
  - a sandbox repository whose issues are written for this lab;
  - parks are labelled for the lab and never reach the owner.
- **What:** 10 runs per class, each on a different sandbox issue, with the fault injected during the stage most likely to meet it.

| Class | Injection |
|---|---|
| 1 | a fault proxy in front of the gateway returns 429 or 5xx for the run's calls |
| 2 | a network policy denies Forgejo to the run's pods for a fixed time |
| 3 | the run's token or wall-clock cap is set below what the task needs |
| 4 | the dependency's endpoint is blocked for the run's pods |
| 5 | the step's pod is deleted mid-step |
| 6 | the run's token mint is refused, or its token revoked mid-run |
| 7 | the step's memory or ephemeral-storage limit is set below its measured peak |

- **Grading:** each injected run is graded exactly like Part A. The injection log is the cause.

## Measures

- **Resilience coverage:** the classes, out of 7, that have at least one **correct** outcome in Part A or Part B. In other words, the classes where a recovery path has been seen to work.
- **Resilience score:** per class, the share of faulted runs graded **correct**. It's reported for Part A and Part B separately, with the counts beside the share.
- **Failure profile:** per class, the shares that are misreported, silent and needless escalations.
- **Recovery:** per class, the median and 90th-percentile time to recover, and the owner minutes spent.
- **Part A against Part B:** for each class with at least 5 Part A episodes, whether the Part B score falls within 20 points of the Part A score. If it does, injection predicts what real faults do.

Every figure is dated.

## Intended outcome (checkable)

A report in `labs/63-factory-resilience/results-<date>.md` gives:

- the coverage;
- each class's score, profile and recovery figures for Part A and Part B;
- the Part A against Part B comparison;
- for each run graded misreported or silent, an issue filed against the workflow that recorded it.

**Graded** `achieved` when all 7 classes have a Part A count (or a recorded gap) and a Part B score from at least 9 graded runs. It's graded `not_achieved` if any class can't be injected, or has fewer than 9 gradable runs. It stays `unknown` until then.

## What would change the book

- **Coverage below 7 of 7** names the classes the factory can't recover from. Chapter 12 then describes how to add a recovery path to a running factory, using those classes.
- **A class whose main failure is misreporting** shows that a typed outcome isn't enough: the outcome's reason must be checked against infrastructure evidence. Both 2026-11-30 episodes point that way, and chapter 11 would say so with numbers.
- **If injection doesn't predict the real data,** chaos-style scores are weak evidence for an agent factory, and chapter 11 reports the gap rather than the score.
