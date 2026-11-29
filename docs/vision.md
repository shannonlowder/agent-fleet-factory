# Vision

**Last updated: 2026-11-29.**

## The problem

Every company wants agents. Few are getting there. The ones that try hit the same walls: cost they can't control, workflows nobody defined, and no agreement on what "done" or "correct" means. Gartner forecasts that over 40% of agentic AI projects will be cancelled by the end of 2027, because of escalating costs, unclear business value or inadequate risk controls ([Gartner newsroom, 2025-06-25](https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027); read 2026-11-29; a forecast, not a measurement).

Engineers feel it first. They've used chat, they've written skills, and they can't make the jump to work they hand off and walk away from.

## Why now

Coding agents went from autocomplete to opening their own pull requests in about a year. The tooling moves monthly; the problems don't. Identity, cost, environments, definitions of done, review: these are software-factory problems we've solved before for people, and they need solving again for agents. A book about one vendor's agent would be out of date before it shipped. A book about the patterns won't.

## How this is different

You don't need another article that answers one question. You need the path from question 1 to question 2, using one fleet the whole way through, with the reasoning and the tradeoffs shown, not just the configuration.

Each chapter follows the same shape, because it's the shape of the questions people actually ask me:

1. **The pattern**, independent of any platform
2. **How I set it up**
3. **How I decided, and what I gave up**
4. **What I use it for**, on a real problem
5. **Try it** on kind

## The evidence

This isn't theory. It comes from a fleet I run every day, and from the numbers it produced, good and bad:

- Moving from hand-held agent steps to agents coupled with CI/CD: on a 14-day Databricks development project for a client, 8 people delivered more issues created, completed, merged and deployed than any single project before it. [PENDING: issue and PR counts, requested from the product owner 2026-11-14, tracked on [issue 9](https://github.com/shannonlowder/agent-fleet-factory/issues/9).]
- I keep a record every time I have to step in, classified by cause. The share fell a long way, held there for weeks, then climbed again when a provider quota ran out and the fleet's own environment failed it. That decline is why the fleet moved to a new workflow engine, and it's in the book. The book gives the rate only from instruments that count every intervention, in chapter 11, dated.
- Switching the harness beat switching the model in 7 of 8 model and task pairs I tested (2026-10-14; fresh seeds, with a Newcombe interval on each difference). The exception was the smallest model on a data-cleansing task. Chapter 4 says what "harness" means here and reports each difference beside its rerun variance.
