"""Tests for release_report.py (issue 24). No network."""
import importlib.util
import pathlib
import unittest

spec = importlib.util.spec_from_file_location("rr", pathlib.Path(__file__).with_name("release_report.py"))
rr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rr)


def signal(label, chapter, state="open"):
    return {"labels": [{"name": label}], "state": state,
            "body": f"### Chapter\n\n{chapter}\n\n### What did you do?\n\nran it"}


class Grade(unittest.TestCase):
    def test_no_signal_is_unknown(self):
        self.assertEqual(rr.grade("4", [], None), "unknown")

    def test_worked_for_me_is_achieved(self):
        self.assertEqual(rr.grade("4", [signal("worked-for-me", "4")], None), "achieved")

    def test_open_didnt_work_beats_worked_for_me(self):
        s = [signal("worked-for-me", "4"), signal("didnt-work", "4")]
        self.assertEqual(rr.grade("4", s, None), "not_achieved")

    def test_closed_didnt_work_no_longer_counts(self):
        s = [signal("worked-for-me", "4"), signal("didnt-work", "4", state="closed")]
        self.assertEqual(rr.grade("4", s, None), "achieved")

    def test_other_chapters_signal_is_ignored(self):
        self.assertEqual(rr.grade("4", [signal("didnt-work", "5")], None), "unknown")

    def test_example_ci_decides(self):
        self.assertEqual(rr.grade("2", [], True), "achieved")
        self.assertEqual(rr.grade("2", [signal("worked-for-me", "2")], False), "not_achieved")

    def test_chapter_10_is_not_chapter_1(self):
        self.assertEqual(rr.chapter_of(signal("worked-for-me", "10")), "10")


class Review(unittest.TestCase):
    def pr(self, merged, last, approved):
        reviews = [{"user": {"login": "owner"}, "state": "APPROVED"}] if approved else []
        return {"merged_at": merged, "last_commit_at": last, "reviews": reviews}

    def test_counts_and_fast_merges(self):
        prs = [self.pr("2026-11-29T10:03:00Z", "2026-11-29T10:00:00Z", False),
               self.pr("2026-11-29T12:00:00Z", "2026-11-29T10:00:00Z", True),
               self.pr("2026-11-29T11:00:00Z", "2026-11-29T10:00:00Z", False)]
        m = rr.review_metrics(prs, "owner")
        self.assertEqual((m["merged"], m["approved_by_author"], m["merged_without_author_review"]), (3, 1, 2))
        self.assertEqual(m["fast_merges"], 1)
        self.assertEqual(m["median_minutes_commit_to_merge"], 60.0)

    def test_unreadable_metrics_render_unknown(self):
        out = rr.render({c: "unknown" for c in rr.CHAPTERS}, {"stars": None}, None, "2026-11-01")
        self.assertIn("- stars: unknown", out)
        self.assertIn("could not be read", out)


if __name__ == "__main__":
    unittest.main()
