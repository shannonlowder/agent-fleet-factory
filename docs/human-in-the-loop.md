# Where the author is in the loop

**Last updated: 2026-11-29.** The book is built the way it tells readers to build a factory. Each loop below states where the author steps in, and why, judged by how reversible a mistake is, how far it spreads, and how soon it would be noticed (issue 24).

| Loop | The author | Why |
|---|---|---|
| Table of contents and chapter outcomes ([outcomes.md](outcomes.md)) | approves each change | They set what every chapter must prove. A wrong one misdirects many chapters, and the error shows up late. |
| Chapter prose | reviews a sample, plus every exception the gates flag | Prose is cheap to revise, and the sourcing check (issue 65) and the scrub catch most of what matters mechanically. |
| Preview releases (`v0.*`) | none: they publish on green gates | A preview is a test edition and is easy to supersede. |
| Editions (`v1.*` and later) | approves the release | An edition is immutable once tagged, and readers cite it. |
| Anything going public (the export, issue 7) | handles held passages only, plus a sampled audit of clean passes | A leak can't be undone, but a deterministic scrub catches most of it before a person needs to look. |

## How the attention spent is measured

Every release report (`scripts/release_report.py`) covers the pull requests merged in the period:
- how many the author approved in a review, and how many merged without one;
- the median minutes from a pull request's last commit to its merge;
- how many merged within 5 minutes of their last commit.

GitHub doesn't record reading time, so the minutes are a proxy. A rising count of fast merges with no review is the rubber-stamp signal.

**First reading (2026-11-29, the 11 pull requests merged since 2026-11-15):** none was approved in a review, the median was 2.3 minutes from last commit to merge, and 6 merged within 5 minutes. That's this book's baseline. It doesn't yet say whether those merges were careful.
