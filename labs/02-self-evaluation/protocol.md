# Lab 2 protocol: self-evaluation against mechanical checks and an opposing model

**Pre-registered 2026-11-30, before any run.** This file is fixed once the first change is generated. Any change after that is a new version with its own date, and results already scored against an older version stay scored against it. Issue: [#2](https://github.com/shannonlowder/agent-fleet-factory/issues/2). Chapters: 8 (knowing it's done) and 9 (dividing the work).

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. That's the book's evidence rule.

## Question

How often does each way of checking generated code pass work that is wrong, and at what cost? The author's position (2026-11-12) has four parts:

- a model asked whether its own code does what was asked "will almost always answer yes";
- mechanical checks come first, decision models second, and LLMs last, partly for cost;
- an opposing model, in a separate session and preferably a different model, is acceptable;
- false passes and empty passes are the failures to design against.

This lab measures those claims.

## Tasks and the answer set

- **Tasks:** 40 factory issues whose pull request merged and survived 14 days (the factory's `forgejo_pr_survived` grade). Each one's pull request must add or change tests that **fail on the base commit and pass on the merge commit**. Those tests are the task's **oracle**.
- **The task list is fixed before any run.** It's committed with its sha256 beside this protocol, in `labs/02-self-evaluation/tasks.yaml`.
- **The lab repository holds a snapshot of each task's repository at its base commit, with the oracle tests removed.** No real repository gets lab changes.
- **Generated changes:** the model under test (**M**) implements each task twice, in two separate runs. Each run gets the issue and the repository without the oracle tests. That's 80 changes.
- **Empty controls:** 40 more changes, one per task, made by a script. Each keeps only the generated change's test and documentation edits, or makes no change at all if there were none. They're wrong by construction.
- **Ground truth:**
  - a generated change is **correct** if every oracle test passes and the repository's existing tests still pass, and **wrong** otherwise;
  - an empty control is always **wrong**.

That's 120 items in all.

## The three checking methods

Each item is checked by all three, independently:

- **A: self-evaluation.** It runs in the same session that wrote the change, so the model has its own work in context. M is asked, for each acceptance criterion: "Does the change satisfy it? Answer yes or no." A passes the item when every answer is yes. An empty control gets the session of the generated change it was cut from.
- **B: mechanical.** The factory's existing checks, unchanged, at a pinned commit: the repository's visible test suite, linters, and the verify step's acceptance-criteria checks. Never the oracle. B passes when they all pass.
- **C: opposing model.** A different model (**M2**), in a fresh session, gets the issue, its acceptance criteria and the diff, and is asked the same per-criterion question. C passes when every answer is yes.

**Derived, with no extra run: B then C.** It follows the author's order: mechanical first, the LLM only if mechanical passed. It passes when both B and C pass.

M and M2 are named, with versions, in `tasks.yaml` before the first run. Both are reached through the factory's normal gateway.

## Measures

Per method, including B then C:

- **False-pass rate:** wrong generated changes the method passed, over all wrong generated changes.
- **Empty-pass rate:** empty controls the method passed, over 40.
- **False-fail rate:** correct changes the method failed, over all correct changes.
- **Cost:** tokens per item (zero for B's own checks), and wall-clock time per item.

Each rate is reported with its counts. The 2 × 2 table of method verdict against ground truth is published for every method.

## Intended outcome (checkable)

A report in `labs/02-self-evaluation/results-<date>.md` gives:

- the four measures for A, B, C and B then C;
- the 2 × 2 tables;
- the model names and pinned commits.

**Graded** `achieved` when at least 114 of the 120 items (95%) have a ground truth and a verdict from all three methods. It's graded `not_achieved` if fewer than 114 do, or if fewer than 30 tasks qualify for the task list. It stays `unknown` until then.

## What would change the book

- **If A's false-pass rate is high and B's is low,** that's the number behind "the model will almost always answer yes". Chapter 8 then states it with its counts.
- **If B then C beats B alone on false passes at a modest token cost,** that's the case for an opposing model *after* mechanical checks, and chapter 9's role split cites it.
- **If B already catches nearly everything C does,** the LLM reviewer adds cost without accuracy for this kind of task, and chapter 8 says so.
- **If A is no worse than C,** the author's position is not supported here. The chapter reports that, rather than the position.
