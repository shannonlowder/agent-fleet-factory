# Lab 49 protocol: do OWASP AIVSS's agentic amplification factors predict real incident impact?

**Pre-registered 2026-11-30, before any scoring.** This file is fixed once the first incident is scored. Any change after that is a new version with its own date, and results already scored against an older version stay scored against it. Issue: [#49](https://github.com/shannonlowder/agent-fleet-factory/issues/49). Chapters: 4, 5, 6, 7 and 11, and the security appendix. Related: #47 (Persistence), #48 (Autonomy and the Mitigation_Factor), #60 (compares its catch rates with these scores).

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. That's the book's evidence rule.

**Build status:** to be filed for the factory when its lab queue has room.

## Question

Do AIVSS's 10 agentic amplification factors predict how bad a real agent incident turns out? And when the factory's own chains are scored with and without their controls, which controls move the score most?

The author decided on 2026-11-15 that the book publishes the factory's checklist scores whatever this lab finds. The lab decides how much weight the book gives them.

## The rubric, pinned

- **The version:** *AIVSS v0.8*, "AIVSS Scoring System For OWASP Agentic AI Core Security Risks" (announced 2026-03-19). Its factor table is Table 2.
- **Read at the primary source.** Before any scoring, the PDF is read and its URL, date read and sha256 are recorded in `labs/49-aivss-amplification/sources.yaml`. A summary is never used.
- **If v1.0 is published before scoring ends,** this lab still scores v0.8. A v1.0 rescore would be a new version of this protocol.
- **The factors:** Autonomy, Tools, Language, Context, Non-Determinism, Opacity, Persistence, Identity, Multi-Agent and Self-Mod. Each is scored 0, 0.5 or 1.
- **The formula:**
  - `AARS = (10 − CVSS_Base) × (Factor_Sum / 10) × ThM`
  - `AIVSS = (CVSS_Base + AARS) × Mitigation_Factor`

## Incident set (fixed before scoring)

- **OWASP's tracker:** every row of OWASP's Agentic Exploits & Incidents tracker (GenAI-Security-Project/GenAI-Agent-Security-Initiative) that has a primary write-up or advisory, as of the freeze date. Each write-up is read at the primary source, and its URL and date are recorded. A row with no primary source is left out, and listed as left out.
- **The fleet's own incidents:** those in its failure catalog, from the factory's own records.
- **Labels:** each incident is labelled *demonstrated* (a researcher's proof of concept) or *in the wild*.
- **Committed first:** the list, with the freeze date and its sha256, goes in `labs/49-aivss-amplification/incidents.yaml` before scoring.

## Scoring, kept blind

There are three scoring roles. Each runs in its own fresh session, on a model named with its version in `incidents.yaml`. The two factor raters use different models from each other.

- **Impact rater.** Reads the write-up's outcome and scores impact only:
  - a tier: none < data exposed < credential stolen < code or data changed < shipped to users, or production destroyed;
  - a reach: one user < one repository < one organisation < the public.
- **Factor raters 1 and 2.** Each gets a description of the system **with the outcome removed** (written by the impact rater's step, and checked to name no outcome). Each scores the 10 factors independently from Table 2.
- **CVSS_Base.** Taken from the incident's published advisory where one exists. An incident without one gets Factor_Sum only, and no AIVSS.

## The factory's chains

- **Two fleets:**
  - the reader's kind fleet in `examples/fleet-on-kind`;
  - the production factory at a pinned commit.
- **Scored twice:** each chain (pickup, plan, implement, verify, submit, pr-review) is scored with its controls, and again as the same chain with the controls removed. The controls are:
  - the argv allowlist;
  - protected paths;
  - base-branch-only dependencies;
  - no tracker credential in model-facing steps;
  - grants.
- **Raters:** the same two factor raters, from written chain descriptions.
- **The table** names the control behind each factor that drops.

## Measures

- **Agreement:** inter-rater agreement per factor (weighted kappa). A factor below 0.6 is flagged as unscorable from its rubric.
- **Prediction:** Spearman rank correlation of Factor_Sum against impact tier, and of AIVSS against impact tier where a CVSS exists.
  - Reported separately for demonstrated and in-the-wild incidents.
  - Each comes with a bootstrap 95% interval (10,000 resamples).
  - An interval that includes 0 is reported as "no evidence of prediction".
- **Which factors matter:** each factor's own correlation with impact tier.
- **The factory table:** each chain's Factor_Sum with and without its controls, and the control behind each drop.

## Intended outcome (checkable)

A report in `labs/49-aivss-amplification/results-<date>.md` gives the measures above, plus the scored factory table that the book's security appendix renders.

**Graded** `achieved` when:

- every incident in the frozen list has an impact score and two factor scores;
- every chain has both scores;
- the correlations are reported.

It's graded `not_achieved` if fewer than 20 incidents qualify, in which case the report gives descriptive statistics only and no correlation. It stays `unknown` until then.

## What would change the book

- **If Factor_Sum predicts impact** (interval above 0), the factory's checklist table carries weight. Chapter 11 says how much, with the interval.
- **If it doesn't,** the table is published as a design checklist with an explicit note that the scale doesn't predict impact. This follows the author's 2026-11-15 decision to publish it either way.
- **Factors that raters can't agree on** are marked in the book as unscorable from the rubric as written.
- **The controls behind the largest drops** are named in chapters 5, 6 and 7, as the dials that matter most.
