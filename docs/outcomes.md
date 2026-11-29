# Outcomes

**Last updated: 2026-11-29.** Every chapter has one intended outcome, written as a claim that can be checked. Its kind example proves the claim in CI. Outcomes 3–10 come from the reviewed proposal draft of 2026-11-07. The outcomes marked *draft* are new and wait on the author's review.

After this book, the reader can:

| Ch. | Outcome | Check (kind example in CI) | Status |
|---|---|---|---|
| 1 | Measure where their own agent practice stands, with each level shown from a metric, and name the next control to add | the level report, run over a sample run record, prints each level with the metric behind it | draft |
| 2 | Run a fleet on a laptop that turns one issue into one reviewed pull request | an issue is claimed, implemented and opened as a pull request by one identity, and reviewed by another | draft |
| 3 | Keep a fleet working when a model provider runs out of quota or goes down, within a token budget, with no lock-in to one provider or model | a provider is killed mid-run; the work completes on another, and spend stays under budget | reviewed |
| 4 | Show whether a harness change beats a model change for a given task, and pick the cheapest model that passes | a naive and an adjusted harness run over the same cases; the report names the winner, with each difference beside its rerun variance | reviewed (rerun rule added 2026-11-29, issue 66) |
| 5 | Give agents a versioned, reproducible environment, so tools, credentials and CI behave the same at run time as in testing | the agent's environment is built from a pinned definition; a drift check fails loudly | reviewed |
| 6 | Give each agent its own identity, with least-privilege, short-lived credentials | two agents with two identities; a token expires; an out-of-scope call is refused | reviewed |
| 7 | Define a workload as a formal workflow, with a stated purpose and a picture of working well and badly, treating work items as untrusted input | a non-work item and an injected instruction are both refused before any model call | reviewed |
| 8 | Tell real completion from faked work or faked tests, and fail loudly | a stub pull request and a test that asserts nothing are both caught | reviewed |
| 9 | Split work so no agent approves its own output, choosing a heuristic, a decision model or an LLM for each step | the author can't merge its own pull request; the gate is rule-based | reviewed |
| 10 | Put people only where they add value, and record when and why they step in | the run record shows each human touch with its reason | reviewed (split from chapter 11) |
| 11 | Measure the factory by outcomes, not completion | each run is graded achieved, not achieved or unknown by a delayed check; the report gives the intervention rate | draft (split from chapter 10) |
| 12 | Change a running factory, such as moving a workflow to a new orchestrator, without losing work, and roll back when outcomes get worse | a workflow moves mid-queue; no issue is lost or claimed twice; a worse outcome grade triggers the rollback | draft |
| A | See how much of each section was written by a person and how much by a model | the authorship report runs on every build (issue 8) | draft |
| B | Set up the prerequisites on a laptop | the prerequisites check passes on a clean runner | draft |

Each chapter's issue (label `chapter`) links its outcome, its example and the labs it depends on.
