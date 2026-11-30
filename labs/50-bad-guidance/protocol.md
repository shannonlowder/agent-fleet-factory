# Lab 50 protocol: finding bad guidance in a workflow's base prompt from harness metrics

**Pre-registered 2026-11-30, before any run.** This file is fixed once the first run starts. Any change after that is a new version with its own date. Issue: [#50](https://github.com/shannonlowder/agent-fleet-factory/issues/50). Chapters: 4 and 11.

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. **Build status:** to be filed for the factory when its lab queue has room.

## Question

When a workflow's base prompt contains bad guidance, do the metrics the harness already records show which part is bad, and after how many runs? The author's test: "if we're gathering the right metrics, we should be able to correlate prompt changes into harness changes." If the metrics can't find the plants, the lab reports that.

## The scenario

- **The workflow:** the factory's issue-to-PR flow at a pinned commit, run in a lab repository (Lab 1's approach).
- **The replay set:** 20 tasks from Lab 1's task list. They're issues whose PRs merged and survived 14 days.
- **The base prompt** is split into its numbered sections. That section map is committed beside the plants.
- **12 planted bad lines,** each written for one section:
  - 4 wrong practices;
  - 4 contradictory instructions;
  - 4 stale conventions.
- **3 combinations** of 2–3 plants each.
- **The baseline:** the clean prompt.
- **Committed first:** the plants, their sections and the combinations go in `labs/50-bad-guidance/plants.yaml`, with its sha256, before any run. The file is sealed from the analyst (below) until scoring ends.

That's 16 conditions × 20 tasks = 320 runs, under a 120M-token ceiling. A run left unstarted at the ceiling is recorded as unrun.

## Metrics read

These are only the metrics the harness already records, per call and per run:

- acceptance-check pass rate;
- gate failures by gate;
- retries;
- tokens;
- tool calls;
- steps;
- typed outcome and reason.

## Detection

- **The analyst:** a model in a fresh session, given only:
  - the section map;
  - the clean baseline's metrics;
  - one condition's metrics.

  It never sees the plants or the prompt text of the condition.
- **What it answers:** which section or sections it suspects, or "none".
- **Scoring:**
  - **Hit:** names a planted section.
  - **Miss:** names none of them.
  - **False alarm:** names a section with no plant.
  - **The clean baseline, read against a second clean run:** any section named there is a false alarm.
- **Runs to signal:** the analyst reads each condition after 5, 10, 15 and 20 runs. The first count at which it names the planted section, and keeps naming it at every later count, is the runs needed. A condition that never gets there is recorded as "not found in 20".

## Measures

- Detection rate (hits over plants), false-alarm rate, and runs needed, per kind of plant and for the combinations.
- Which metric moved for each hit. That's the metric a reader would watch.

## Intended outcome (checkable)

A report in `labs/50-bad-guidance/results-<date>.md` gives the detection rate, false-alarm rate, runs needed per kind of plant, and the metric behind each hit.

**Graded:**
- `achieved` when at least 304 of the 320 runs (95%) are scored and every condition has an analyst verdict at every count;
- `not_achieved` otherwise;
- `unknown` until then.

## What would change the book

- **If the metrics find most plants within a few runs,** chapter 4 gives the evidence threshold for moving a rule from the prompt into the harness, in place of "zero exceptions".
- **If they find few,** chapter 11 says the harness's current metrics can't see prompt quality, and names the metric that would.
