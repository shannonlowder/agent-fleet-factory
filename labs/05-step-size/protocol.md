# Lab 5 protocol: step size against lost progress

**Pre-registered 2026-11-30, before any run.** This file is fixed once the first run starts. Any change after that is a new version with its own date, and results already scored against an older version stay scored against it. Issue: [#5](https://github.com/shannonlowder/agent-fleet-factory/issues/5). Chapters: 9 (dividing the work) and 8 (knowing it's done).

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. That's the book's evidence rule.

**Build status:** to be filed for the factory when its lab queue has room.

## Question

How long should one agent step be? A short step loses less work when a run is interrupted, but every boundary between steps costs something. That's the extra planning, the context rebuilt, and the checkpoint written.

The author's position (2026-11-14) is that steps should be flexible but generally short, and that the choice is the reader's organisation's, with guidance. This lab supplies the guidance: a way to choose a step size from your own interruption rate and cost of rework. It doesn't produce a fixed number.

## What the factory does today

These numbers come from `docs/issue-implement-design.md` in the factory's repository, at the pinned commit:

- **Splitting:** an issue whose plan exceeds 200 changed lines, 5 files or 8 edits is split into 2–5 children.
- **Implement caps:**
  - 40 tool calls in total;
  - 12 exploration calls before the first edit;
  - 600k tokens per run.
- **Checkpoints:** a checkpoint every 5 turns, and on any unfinished end. A restarted pod replays the checkpoint's applied edits and carries its counters over.

## Configurations

All four configurations use the same model, named with its version in `issues.yaml`.

| Config | Split budget (lines / files / edits) | Implement caps (tool calls / tokens) | Checkpoint every |
|---|---|---|---|
| **L** (long) | none: the issue is one step | 80 / 1.2M | 5 turns |
| **D** (default) | 200 / 5 / 8 | 40 / 600k | 5 turns |
| **S** (short) | 100 / 3 / 4 | 20 / 300k | 5 turns |
| **D1** (default, dense checkpoints) | 200 / 5 / 8 | 40 / 600k | 1 turn |

D1 separates the cost of checkpointing from the cost of step size.

## Issues and runs

- **The issues:** 20 refined factory issues that merged and survived 14 days, and that need at least two plan files (so the split configurations actually split). The list is fixed before any run, committed with its sha256 in `labs/05-step-size/issues.yaml`.
- **The lab repository:** a snapshot of each issue's repository at its base commit, using Lab 1's lab-repository approach. No real repository gets lab runs.
- **Each configuration runs each issue twice:**
  - **clean:** no interruption;
  - **interrupted:** the implement pod is deleted when it reaches **half of its configuration's tool-call cap** (40, 20, 10 and 20 calls for L, D, S and D1). That happens once per step, at that step's own half-way point.

  That's 20 × 4 × 2 = 160 issue runs, plus whatever children the split configurations create.
- **Token ceiling:** the lab stops at 150M tokens in total. Any run left unstarted at that point is recorded as unrun, never scored.

## Measures

Per configuration, with counts:

- **Lost progress per interruption,** from the implement event log. It's the tokens and tool calls spent between the last checkpoint and the kill, plus any calls the resumed step repeats (same tool, same argument hash).
- **Boundary overhead:** the tokens and wall-clock time spent on splitting, on planning each child, and on writing checkpoints, per landed issue.
- **Cost per landed issue:** total tokens and wall-clock time per issue whose work passes the factory's verify, in clean runs and in interrupted runs.
- **Landing share:** the issues that land, over the issues run, for clean and interrupted runs.
- **Cap hits:** runs that ended on a cap rather than a finish, per configuration.

## The decision framework (the lab's real output)

From the measures above, the report fits per configuration:

> expected cost per landed issue = clean cost + (interruption rate × lost progress per interruption) + boundary overhead

It then shows which configuration is cheapest across a range of interruption rates, from 0% to 30% of steps. A reader puts in their own interruption rate, read from their own run records, and reads off a step size. Both the formula and the chart are published, along with the factory's own measured interruption rate for comparison.

## Intended outcome (checkable)

A report in `labs/05-step-size/results-<date>.md` gives the measures for all four configurations, the fitted framework and its chart, and the model, pinned commit and tokens used.

**Graded** `achieved` when at least 152 of the 160 issue runs (95%) are scored, or every run started before the token ceiling is scored. It's graded `not_achieved` if fewer than 15 issues qualify, or fewer than 152 runs are scored for any other reason. It stays `unknown` until then.

## What would change the book

- **If S loses much less per interruption but costs more per landed issue,** the framework's crossover point is the guidance. Chapter 9 publishes it, instead of a rule like "3–10 steps".
- **If D1 recovers most of S's advantage at less cost,** checkpoints, not short steps, are what protect progress. Chapter 8 says so.
- **If L lands as often as D at lower cost,** the factory's split rule is too eager, and chapter 9 reports that against the author's "generally short" position.
