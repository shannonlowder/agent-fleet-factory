# Lab 55 protocol: delivery drift, one shared harness against per-project instruction files

**Pre-registered 2026-11-30, before any run.** This file is fixed once the first run starts. Any change after that is a new version with its own date. Issue: [#55](https://github.com/shannonlowder/agent-fleet-factory/issues/55). Chapters: 4, 11 and 12.

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. **Build status:** to be filed for the factory when its lab queue has room.

## Question

When an organisation sets one standard of delivery, does enforcing it once in a shared harness keep delivery more consistent across projects than writing it again in each project's instruction files? And how fast do the per-project copies drift as the standard changes? The issue's formula is the prediction under test: with per-project copies, conformance after k changes is (1−p)^k. The lab measures p, rather than assuming it.

## Setup

- **The projects:** 5 unrelated lab repositories, snapshots of fleet repos:
  - a Python service;
  - a Terraform root;
  - a JavaScript extension;
  - a docs repo;
  - a data pipeline.
- **The tasks:** 6 tasks per repository, fixed.
- **The standard:** 10 checkable rules (the issue's examples, completed to 10), each with a mechanical check that decides conformance from the PR and the run record.
- **The changes:** 6 changes to the standard, applied in order:
  - 2 rules added;
  - 2 tightened;
  - 1 retired;
  - 1 reworded with the same meaning.
- **Committed first:** the repositories, tasks, standard, checks and change sequence go in `labs/55-delivery-drift/setup.yaml`, with its sha256, before any run.

## Arms

- **A: per-project instruction files.** Each repository gets its own instruction file stating the standard. Each one is written in a separate agent session, as separate teams would write them. Each change is propagated by an agent session per repository, editing that repository's file. Nothing checks whether a file is updated, and nothing enforces the rules.
- **B: one shared harness.** The standard is enforced as harness checks, with one config file per repository (the way the factory's `factory-config.yaml` works). Each change is one edit to the harness.

## Runs

Both arms run every task in every repository at the initial standard and after each of the 6 changes. That's 2 × 5 × 6 × 7 = 420 runs, under a 150M-token ceiling. A run left unstarted at the ceiling is recorded as unrun.

## Measures

- **Conformance** per rule, per repository, per change step, and its spread across repositories.
- **p,** the copy miss rate: per change, the share of arm A instruction files that don't state the changed standard correctly afterwards. This is checked mechanically against the change's wording.
- **The prompt miss rate:** runs in arm A that broke a rule their own instruction file stated correctly.
- **Maintenance:** edits per change, agent tokens per change, and the time from a change until every repository conforms, or never.
- **The formula:** the fitted p and prompt miss rate, plugged into the issue's formula, against the observed conformance curve.

## Intended outcome (checkable)

A report in `labs/55-delivery-drift/results-<date>.md` gives:

- a chart of conformance against change step for each arm;
- the per-change maintenance cost;
- the fitted p and prompt miss rate, with their counts.

**Graded:**
- `achieved` when at least 399 of the 420 runs (95%) are scored;
- `not_achieved` otherwise;
- `unknown` until then.

## What would change the book

- **If arm A drifts as the formula predicts,** chapter 12 gives the reader the formula with measured values, to estimate drift for their own number of projects and rate of change.
- **If arm A stays conformant,** because agents propagate changes reliably, the per-project approach costs maintenance but not consistency, and the chapter says so.
