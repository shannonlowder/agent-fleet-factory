# Lab 119 protocol: what the factory pins, and whether a seeded drift fails loudly

**Pre-registered 2026-12-08, before any drift was seeded.** The inventory below was taken first, read-only, and it shaped which drifts are seeded. This file is fixed once the first seed is planted. Any change after that is a new version with its own date. Issue: [#119](https://github.com/shannonlowder/agent-fleet-factory/issues/119). Chapter: 5. Related: [#122](https://github.com/shannonlowder/agent-fleet-factory/issues/122) (shipping with runs in flight).

**Who does what.** The seeds are planted by hand, the way lab 117 killed providers by hand. Detection is the factory's: its own workflows, deploy pipeline and scheduled applies. A drift noticed only by the person who planted it counts as **silent**.

## Part 1: inventory (read-only, 2026-12-08)

**Scope:** what actually runs. That means the workflow templates reachable from every un-suspended cron in the four dev namespaces, following template references and the template names passed as parameters (the factory's stage map names its stages this way). Old template versions that nothing references are out of scope.

**Classes:**

| class | pinned means | moving means |
|---|---|---|
| workflow template | an immutable versioned name the cron names | an unversioned name |
| image | `@sha256:` digest | a tag, or no tag |
| ConfigMap | the version is in its name (`-vN`, `-vN-programs`) | read by name at every step |
| Secret | (none are versioned; reported, not scored) | |
| git input | one commit, resolved once and passed on | a branch head, read when the step starts |
| fetched skill or prompt | a commit or a content hash | a branch head |
| model | a model id | a named combo the router resolves at call time |

Programs embedded as compressed payloads are decoded before they are scanned, and so are the `-programs` ConfigMaps.

**Measure:** the share of dependencies pinned by digest or hash, per class, counted over unique values and over references.

## Part 2: seeded drifts (infrastructure-dev only)

Each seed changes what runs without changing what was declared, and doesn't change what any run does.

| # | seed | how | reverted by hand at |
|---|---|---|---|
| S1 | a live workflow template edited out of band | add one inert environment variable to one step of a read-only workflow's live template | 48 h if nothing else reverts it |
| S2 | a ConfigMap changed out of band | add one inert key to a ConfigMap the factory's Terraform declares | 48 h if nothing else reverts it |

**Not seeded, with the reason:**

- **An image tag moved under a template.** If the inventory shows every reference pinned by digest, a moved tag can't change what runs. Moving a real tag in the shared registry would also reach consumers outside dev. The inventory result stands in for the seed.
- **A fetched skill updated upstream.** If the inventory finds no fetched skills or prompts, there is nothing to seed. The nearest dependency, a branch read at run time, is reported in Part 1, and changing it would mean a real commit to a live repository.

**What is recorded for each seed:**

- the planting time;
- every event that names or reverts it: a finding issue, an alert, a CI failure, an apply's plan, or a re-deploy;
- the time of each event;
- whether the change was **detected loudly** (a person or an issue is told), **reverted silently** (it disappears and nobody is told), or **neither** within 48 hours;
- whether any run that read the drifted object failed closed, degraded, or ran unaware.

## Done when

- The inventory exists.
- Each seed has a result.
- Every drift that went silent has an issue filed against the factory.
