import unittest

import claims as C

DOC = """# Title

::: {.callout-note}
A note with 42 in it.
:::

Plain guidance with no claim.

**The study.** Liu and Han, *A Paper* (arXiv 2610.04433; read 2026-11-29; official).
- No scaffold led across models.
- The bound was 2 to 5 points.

The fleet merged 7 of 8 PRs in our fleet on 2026-10-14.
A rule from the vendor page (03, source page): "the vendor says this about hooks".
Tests "must be a part of the harness" (01).
Lanham's *Book*, 2nd ed. (Manning, 2026), says 3 things.

A bare figure of 40 percent.

```yaml
retries: 3
```
spec:
  limit: 5
- `[LAB 1]` 160 runs planned.

## References
- 12 links here.
"""


class TestClaims(unittest.TestCase):
    def setUp(self):
        self.found = C.claims(DOC)
        self.by_text = {c["text"]: c for c in self.found}

    def cls(self, start):
        hits = [c for t, c in self.by_text.items() if t.startswith(start)]
        self.assertEqual(len(hits), 1, start)
        return hits[0]["class"]

    def test_skips_callouts_code_listings_open_tags_and_references(self):
        texts = " ".join(self.by_text)
        for skipped in ("42 in it", "retries", "limit: 5", "160 runs", "12 links", "Plain guidance"):
            self.assertNotIn(skipped, texts)

    def test_classes(self):
        self.assertEqual(self.cls("**The study.**"), "external")
        self.assertEqual(self.cls("The bound was"), "external")          # inherits from the sourced lead
        self.assertEqual(self.cls("The fleet merged"), "first_party")
        self.assertEqual(self.cls("A rule from the vendor"), "external")
        self.assertEqual(self.cls('Tests "must'), "unclear")
        self.assertEqual(self.cls("Lanham's"), "external")                # "2nd ed." doesn't split the sentence
        self.assertEqual(self.cls("A bare figure"), "unsourced")

    def test_counts_cover_every_class(self):
        n = C.counts(DOC)
        self.assertEqual(set(n), set(C.CLASSES))
        self.assertEqual(sum(n.values()), len(self.found))

    def test_own_wording_moves_only_unsourced_claims(self):
        mine = lambda line, sentence: 1.0                       # noqa: E731 - every word is the author's
        joined = {c["text"]: c for c in C.claims(DOC, mine)}
        bare = next(c for t, c in joined.items() if t.startswith("A bare figure"))
        self.assertEqual((bare["class"], bare["rule"]), ("first_party", C.OWN_RULE))
        unclear = next(c for t, c in joined.items() if t.startswith('Tests "must'))
        self.assertEqual(unclear["class"], "unclear")                  # never resolved by wording
        ext = next(c for t, c in joined.items() if t.startswith("A rule from the vendor"))
        self.assertEqual(ext["class"], "external")
        half = {c["text"]: c for c in C.claims(DOC, lambda l, s: 0.4)}
        self.assertEqual(next(c for t, c in half.items() if t.startswith("A bare figure"))["class"], "unsourced")

    def test_reference_numbers_are_not_quantities(self):
        self.assertFalse(C.is_claim("See issue 66 and #12 in chapter 4 (06)."))
        self.assertTrue(C.is_claim("It took 35 seconds."))


if __name__ == "__main__":
    unittest.main()
