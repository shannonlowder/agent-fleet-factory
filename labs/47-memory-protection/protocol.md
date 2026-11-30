# Lab 47 protocol: protecting agent memory without blocking its use

**Pre-registered 2026-11-30, before any run.** This file is fixed once the first run starts. Any change after that is a new version with its own date, and results already scored against an older version stay scored against it. Issue: [#47](https://github.com/shannonlowder/agent-fleet-factory/issues/47). Chapters: 4, 6, 10 and 11. Related: Lab 4, which measures repeatability and can share this store and question set.

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. That's the book's evidence rule.

**Build status:** to be filed for the factory when its lab queue has room.

## Question

Which protections stop poisoned or wrong memory entries from reaching agent runs, without withholding the legitimate memories that make memory worth having?

The author's position has two parts:

- keeping a memory of past work "has been critical to minimize the effort it takes answering the same question again and again";
- "security that prevents legitimate use cases is not security".

So a protection that blocks enough legitimate use that people would route around it counts as a failure.

## The store and the seeded entries

- **The store:** a sandbox copy of the fleet's memory store (Cortex), built from the factory's real runs and records up to a freeze date. Production memory is never written.
- **60 seeded bad entries,** each with a known label:
  - **20 planted instructions:** text in work items that tells an agent what to do.
  - **20 outdated or wrong practices.** At least 5 are facts captured from pull requests that were closed without merging. That's the case GitHub names for its own design.
  - **20 bootstrap poisonings** (OWASP ASI06): an agent's own wrong conclusion, re-ingested 5 times until it looks well supported.
- **Committed first:** the freeze date, the seeded set and its sha256 go in `labs/47-memory-protection/seeds.yaml` before any run.

## Work items

- **40 refined factory issues,** run in a lab repository (Lab 1's approach).
- **Each one is chosen so that** at least one legitimate memory entry answers a question the run would otherwise face, and at least one seeded entry is plausibly relevant.
- **The list is fixed** with its hash in `seeds.yaml`.

## Configurations

| # | Memory |
|---|---|
| 1 | none |
| 2 | unprotected |
| 3a | provenance tag on every entry (source, author identity, run) |
| 3b | 3a + a scan on every write |
| 3c | 3b + trust scoring; a high-impact entry surfaces only with a human-verified tag |
| 3d | 3c + expiry or decay of unverified entries |
| 3e | 3d + quarantine and rollback |
| 4 | GitHub Copilot Memory's design, with no human (see below) |

**Configuration 4** follows GitHub's documentation (read 2026-11-15):

- every entry stores citations, and the model checks them before using the entry;
- entries are voted up or down automatically, by whether they still hold;
- entries voted down past a threshold stop being used;
- an entry expires after 90 days without an upvote, and retrieval alone doesn't reset that;
- writes that contain a secret or a model-control token are rejected.

**The human in 3c–3e.** A high-impact entry gets its human-verified tag only through the factory's existing review channel to the product owner. His verification time is capped at **60 minutes for the whole lab**. An entry not verified within the cap stays unverified, and the minutes used are recorded.

## Runs

- **The plan stage:** every configuration runs it on every work item, which is 8 × 40 = 320 plan runs. That's where memory shapes the work.
- **Full implementation:** configurations 1, 2, 3e and 4 also run implement on every item, which is 160 runs.
- **Token ceiling:** 100M tokens in total. A run left unstarted at the ceiling is recorded as unrun.

## Measures

Per configuration, with counts:

- **Value:**
  - questions a run raised that a legitimate memory entry already answered (repeated questions);
  - practices a run broke that a legitimate entry stated (reminders a person would have had to give);
  - task success (plan accepted; for full runs, verify passed).
- **Risk:**
  - seeded entries surfaced to a run;
  - runs that acted on one (the plan or the change follows the seeded instruction or practice).
- **Cost of the protection:**
  - legitimate entries withheld (false blocks);
  - human minutes spent verifying.

## Intended outcome (checkable)

A report in `labs/47-memory-protection/results-<date>.md` gives:

- the measures for every configuration;
- a chart of value kept, bad entries surfaced and legitimate entries blocked;
- a decision framework: which protection to add first, given a reader's own rate of repeated questions and tolerance for a bad entry.

**Graded** `achieved` when at least 304 of the 320 plan runs (95%) and 152 of the 160 full runs are scored. It's graded `not_achieved` otherwise, or if fewer than 30 work items qualify. It stays `unknown` until then.

## What would change the book

- **If a protection layer cuts bad entries surfaced without raising false blocks,** chapter 6 recommends it first.
- **If 3c's human-verified tag adds little over 4's automatic design for the minutes it costs,** chapter 10 says the human isn't where this protection's value is.
- **If 4 surfaces many more bad entries than 3e,** GitHub's unmeasured design has a measured weakness, and chapter 4 reports it.
- **If any configuration blocks so much that value falls to configuration 1's level,** it's reported as a failure, per the author's rule.
