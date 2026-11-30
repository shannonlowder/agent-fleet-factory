# Lab 3 protocol: decomposition from a bare prompt against refinement with the organisation's values

**Pre-registered 2026-11-30, before any run.** This file is fixed once the first decomposition runs. Any change after that is a new version with its own date, and results already scored against an older version stay scored against it. Issue: [#3](https://github.com/shannonlowder/agent-fleet-factory/issues/3). Chapters: 7 (defining the work) and 9 (dividing the work).

**Who runs it.** The factory's own identities, as Argo workflows, never Claude or `lthorn`. That's the book's evidence rule.

**Build status:** to be filed for the factory when its lab queue has room.

## Question

Does a decomposition step that has the organisation's values, its knowledge base and the factory's limits split an epic into better child issues than a model given a bare "split this"? And how much of any difference comes from the checks, and how much from the values and knowledge?

This tests a decision of the author's (2026-11-12): plans are approved at the epic, and the split into stories runs unattended. That's sound only if the unattended split is good.

## Epics

- **20 epics** from the factory's own repositories. Each has at least 3 acceptance criteria. Each is either closed with its work merged, or approved and not yet decomposed.
- **The list is fixed before any run.** It's committed, with its sha256, in `labs/03-decomposition/epics.yaml`, along with each epic's acceptance criteria as ids (`AC1`, `AC2`, ...) and the repository commit it's split against.

## Arms

All three arms use the same planning model, named with its version in `epics.yaml`.

- **A: bare.** The model gets the epic's text and "Split this epic into child issues, each small enough for one agent run." That's all: no repository tree, no limits, no checks.
- **B: the factory's checked split.** The factory's `epic-decompose` at a pinned commit, unchanged:
  - the repository tree and the factory's limits;
  - the split validator;
  - the typed coverage check;
  - a second model's reading;
  - one repair turn.
- **C: checked split, plus values and knowledge.** B, plus two things in the proposer's context:
  - the organisation's written values (the value ontology and the standing answers that apply to the repository);
  - knowledge-base recall for the epic (the factory's normal Cortex recall).

  The exact text added is recorded per run.

Each arm runs on each epic **twice**, in separate runs. That's 120 decompositions.

## How each decomposition is scored

- **Gaps:** acceptance criteria of the epic that no child covers.
- **Overlaps:** pairs of children that cover the same criterion with the same kind of change.
- **Unlandable children:** a child the factory's plan stage (its gate, at the pinned commit) refuses or finds over budget. That makes it too big or too vague for one agent run. This is mechanical: the factory's own gate decides.

**Who decides gaps and overlaps.** Two grading models, each different from the planning model and from each other, work independently, in fresh sessions, from a fixed rubric. Each maps every child to the criteria it covers and lists overlapping pairs. Where they agree, that's the score. Where they disagree, the item is **unresolved**: it's reported separately, never decided by a third reading. The two graders' agreement rate is reported.

Arm B's own coverage check and second reading are part of the arm, not part of the scoring.

## Measures

Per arm, with counts:

- gaps per epic, and the share of epics with any gap;
- overlaps per epic;
- the share of children that are unlandable;
- children per epic;
- tokens per decomposition;
- the graders' agreement, and the unresolved items.

The **A against B** difference is what the checks are worth; **B against C** is what the values and knowledge are worth.

## Intended outcome (checkable)

A report in `labs/03-decomposition/results-<date>.md` gives the measures above for all three arms, with the model names, pinned commits and grader agreement.

**Graded** `achieved` when at least 114 of the 120 decompositions (95%) are scored, and grader agreement is reported. It's graded `not_achieved` if fewer than 114 are scored, or if fewer than 15 epics qualify. It stays `unknown` until then.

## What would change the book

- **If A shows many more gaps and unlandable children than B,** that's the number behind "a vague prompt fails when agentic work meets a business's workflows". Chapter 7 cites it.
- **If C beats B,** the organisation's values and knowledge measurably improve the split, and chapter 7's "make values explicit" earns a number.
- **If C doesn't beat B,** the checks do the work and the values add tokens. The chapter says so and keeps values for other reasons, stated.
- **If B leaves gaps the graders agree on,** unattended decomposition isn't yet sound. Chapter 9 says where a person or a stronger check is still needed.
