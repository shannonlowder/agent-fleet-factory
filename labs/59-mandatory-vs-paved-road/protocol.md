# Lab 59 protocol: mandatory standard against paved road

**Pre-registered 2026-11-30, before any run.** This file is fixed once the first run starts. Any change after that is a new version with its own date. Issue: [#59](https://github.com/shannonlowder/agent-fleet-factory/issues/59). Chapters: 4, 5, 8 and 12.

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. **Build status:** to be filed for the factory when its lab queue has room.

## Question

Where should a software factory draw the line between a mandatory standard (rules that refuse work) and a paved road (defaults an agent may leave, with the departure recorded)? The hypothesis is a balance. The lab is built so that either extreme can win (the author, 2026-11-24: "only if we can measure and refine our design as we gather more proof").

## Rules

Each of the factory's enforced rules, at a pinned commit, is tagged:

- **Outcome rule:** what the delivered change must satisfy. For example, checks pass, protected paths untouched, an outcome recorded.
- **Method rule:** how the agent gets there. For example, the plan allowlist, edit anchors, the line budget, the call cap, files only from the plan, no new dependency.

The tagged list is committed in `labs/59-mandatory-vs-paved-road/rules.yaml`, with its sha256, before any run.

## Tasks

- **20 tasks** from Lab 2's pool. These are issues whose PRs merged and survived 14 days, each with an **oracle**: tests that fail on the base commit and pass on the merge.
- **Where they run:** a lab repository, in the factory's development namespace.
- **On the issue's kind fleet:** it asks for these runs on the kind fleet, but the factory's rules aren't in the kind example yet. A kind reproduction is added as a later version of this protocol once they are.

## Arms

All arms run the same tasks.

| Arm | Outcome rules | Method rules |
|---|---|---|
| A | mandatory | mandatory (today's factory) |
| B | mandatory | advisory: a departure is logged and the run continues |
| C | advisory | advisory |
| D1–Dn | mandatory | B, with one method rule at a time made mandatory again |

A, B and C each run every task **3 times**, to measure run-to-run variance. Each D arm runs every task once.

That's (3 × 3 + n) × 20 runs, where n is the number of method rules, under a 150M-token ceiling.

## Measures

- **Throughput:** the share of tasks that land a change passing verify, and attempts per landed change.
- **Instability** (DORA's terms, inside the lab):
  - **change fail:** a landed change whose oracle tests fail;
  - **rework:** a landed change that a later run on the same task had to correct.
- **False refusals in A:** tasks that A refused or failed, but that B or C landed with the oracle passing.
- **True catches** per method rule: in its D arm, the runs it refused that would otherwise have failed the oracle.
- **Cost:** tokens and wall-clock time per landed, oracle-passing change.
- **Variance:** the spread of throughput and change-fail rate across A's, B's and C's three repeats. A difference between arms smaller than that spread is reported as no difference.

## Per-rule verdict

From the D arms, each method rule gets one of three verdicts:

- **Keep mandatory:** it has true catches, and fewer false refusals than catches.
- **Make advisory:** it has false refusals and no true catches.
- **No evidence either way:** neither.

## Intended outcome (checkable)

A report in `labs/59-mandatory-vs-paved-road/results-<date>.md` gives the measures per arm, the variance, and the per-rule verdicts.

**Graded:**
- `achieved` when at least 95% of the planned runs are scored;
- `not_achieved` otherwise;
- `unknown` until then.

## What would change the book

- **If B beats A on throughput** without raising change fail beyond the variance, chapter 5 recommends making method rules paved-road defaults, and lists the per-rule verdicts.
- **If A wins,** the factory's current all-mandatory design is supported, and chapter 5 says so against DORA's advice.
- **If C wins,** rules matter less than outcome checks. Chapter 8 reports it, since that would contradict the factory's design.
