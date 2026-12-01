# How this book is made

I write with AI tooling, the same kind of fleet this book teaches you to build. I don't hide that, and I don't apologize for it. It's how one person keeps up with a consulting day job, a lab full of experiments, a weekly blog, and a book.

Here's the split:

- **I decide.** What the book covers, the order, every chapter's outcome, what stays and what gets cut, and when something ships. Those decisions come from running this fleet in production, and they're the part you can't get from a model.
- **I contribute.** My answers to interview questions, my revision notes, my data, my mistakes.
- **The tooling drafts, checks and builds.** Drafts from my notes, checks of claims against their sources, voice checks, the site, the PDF and the EPUB.

**The ledger.** Every one of those events lands in an authorship ledger. [`authorship/log.jsonl`](authorship/log.jsonl) is its public copy for this book: one line per event, hash-chained so an edit or deletion shows. It holds no text. A commit's line holds the sha256 of the lines that commit added, so you can rebuild the text from git and check it. My notes and messages to the tooling stay private, so their lines carry no hash.

Every build recomputes the numbers with [`scripts/authorship.py`](scripts/authorship.py) (Apache-2.0). Every release attaches them as `authorship-report.json`, beside the PDF and EPUB, and summarises them in the release notes, so each edition keeps its own figures. For each chapter and for the whole book, it reports:

- **decided:** the share of recorded decisions that were mine;
- **words:** each word of the chapter as it stands, classed as expressed (my wording), paraphrased, generated, or unattributed;
- **value source:** whether each claim comes from my own data, an external source, or the model alone.

A chapter with no events fails the build.

As of 2026-12-01 (*observed*), the whole book reads like this:

- **Decided:** 100% of 71 recorded decisions were mine, and Claude carried out 10 of them on my instruction. That 100% is high for a reason: the choices a model makes while drafting aren't recorded as decisions yet.
- **Words:** 27% of the words are mine (26% expressed, under 1% paraphrased), 70% generated and 4% unattributed. My share is chapter 7, which I wrote, and chapter 1, which I rewrote; the other chapters are still drafts the tooling wrote from my briefs.
- **Value source:** of 147 claims (a sentence with a number, a quotation, a CVE or a sourcing mark), 46 rest on my own data or words, 9 on an external source, 23 name no source, and 69 are *unclear*. A claim that names no source but is written in my own words counts as mine. Most unclear claims are still in the drafts that cite a source discussion only by number, such as "(03)". [`scripts/claims.py`](scripts/claims.py) applies the rules, and you can rerun them on any chapter.

**What you can't recompute here.** Credit from my private notes is counted in my private ledger and left out of this report, so the `expressed` share here can only be lower than the true figure. The report lists each gap. Words I gave as answers or dictation that shaped a draft aren't credited yet either ([issue 8](https://github.com/shannonlowder/agent-fleet-factory/issues/8)). Appendix A will walk through all of it.

If a number in that ledger ever looks bad, you'll see it. That's the point.
