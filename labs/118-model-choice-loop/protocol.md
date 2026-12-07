# Lab 118 protocol: model choice as a scheduled design-time loop

**Pre-registered 2026-12-07, before any scheduled run.** This file is fixed once the first scheduled run starts. Any change after that is a new version with its own date, and runs already scored against an older version stay scored against it. Issue: [#118](https://github.com/shannonlowder/agent-fleet-factory/issues/118). Chapter: 3 (the model is not the agent). Related: [#1](https://github.com/shannonlowder/agent-fleet-factory/issues/1) (rerun variance) and [#117](https://github.com/shannonlowder/agent-fleet-factory/issues/117) (count accounts, not rungs).

**Who runs it.** The factory, as a scheduled Argo workflow named `model-choice`, never Claude or `lthorn`. That's the book's evidence rule. The workflow is built in the factory repo (iac/argo-workflows issue 1350, LAN-only).

**Run 0 is not counted.** On 2026-12-07 the same case set was run once by hand (110 calls) and its result set the three writer combos' order. That run shaped this protocol, so it is the baseline the first scheduled run is compared with, and not one of the four runs.

## Question

Can choosing a model be a scheduled design-time loop that replays a fixed case set and proposes, as a reviewed change, the cheapest combo member that passes? And how often does that loop actually change a member?

## The loop

1. **Replay.** Each run replays the fixed case set below against every candidate of each stage, three times per case.
2. **Decide.** For each stage it finds the cheapest candidate that passes.
3. **Propose.** If that candidate isn't already first in the combo, the run opens at most one pull request against the combo definition, with the evidence in its body. Nothing is applied at runtime, and the router is never written to. A person merges or closes the pull request, with a reason.
4. **Record.** Every call's result and the run's verdict are kept, whether or not anything was proposed.

## Case set (fixed)

Three stages, the three writer combos:

| stage | job | cases | score per case |
|---|---|---|---|
| deep | find the internal fact problems a voice audit found, and don't flag the two items it checked and cleared | 5 posts with a known problem, 2 control posts | 1 if the known problem is found (or, on a control, not flagged), else 0 |
| fast | extract the checkable claims as JSON | the same 7 posts | valid JSON × (½ anchor claim found + ½ numeric recall) |
| chat | pick the right tool as a structured tool call | 4 prompts | 1 if the first tool call is one of the right tools, else 0 |

The posts are pinned at the commit that run 0 read, so the set can't drift.

## Candidates and cost order

- **Candidates:** every member of the stage's combo, plus local models that aren't members. Local models run first.
- **Cost order, cheapest first:** local (time and electricity only), then flat-rate subscription, then metered per token.
- **Not re-measured:** the metered members of these combos are one vendor's, and the factory must not come to depend on that vendor. So the loop does not call them. Their run-0 scores are carried, marked as not re-measured.

## Pass rule

A candidate passes a stage when **both** hold:

- its mean score is not lower than the current first member's by more than the larger of the two rerun spreads (max minus min over the three runs);
- no call failed outright on 2 or more of the 3 runs of any one case.

A difference smaller than the rerun spread is reported as **no difference**, following chapter 4's rule (issue 66).

## Measures

- **Proposals per month, and how many were merged.** Every proposal is merged or closed with a reason.
- **Pass rate.** The cheapest passing candidate's score against the current member's, per stage per run.
- **Cost per case:**
  - wall time for every candidate;
  - electricity for local models: GPU power from the node's exporter, times time. If the exporter has no reading, the figure is reported as unavailable, never as zero;
  - USD for metered models: from the run-0 token counts and the router's price table, since they aren't re-called.
- **Rerun variance** beside every difference.

## Done when

- At least four scheduled runs are recorded.
- Every proposed change has been merged, or closed with a reason.

## What would make the answer "no"

- The loop can't run unattended: two of the first four scheduled runs fail, or end without a verdict for any stage.
- It proposes changes the reviewer rejects as noise: more than half of the proposals are closed because the difference was within the rerun spread or the case set no longer fits the job.
