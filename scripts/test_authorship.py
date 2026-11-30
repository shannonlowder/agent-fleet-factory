import json
import os
import tempfile
import unittest

import authorship as A

SHA = "a" * 64


def ev(i, event="generate", actor="claude", at="2026-11-20T00:00:00+00:00", artifact="book:book/chapters/01-x/index.qmd",
       **kw):
    return {"id": f"{i:032x}", "at": at, "artifact": artifact, "event": event, "actor": actor, "link": "inferred",
            "kind": "commit", **kw}


class TestProject(unittest.TestCase):
    def test_text_becomes_its_hash_and_private_fields_drop(self):
        e = ev(1, text="secret draft", text_field="text_sha", note="his words", inputs=[{"text": "his msg"}],
               detail={"commit": "abc", "session": "s1", "login": "x", "relayed_by": "claude"}, channel="book")
        p = A.project(e)
        self.assertEqual(p["text_sha"], A.sha_of("secret draft"))
        self.assertEqual(p["commit"], "abc")
        self.assertEqual(p["relayed_by"], "claude")
        self.assertEqual(p["inputs"], 1)
        blob = json.dumps(p)
        for private in ("secret draft", "his words", "his msg", "s1", "note", "session", "login"):
            self.assertNotIn(private, blob)

    def test_final_text_goes_to_final_sha(self):
        p = A.project(ev(1, event="decide", kind="approve", text="final", text_field="final_sha"))
        self.assertEqual(p["final_sha"], A.sha_of("final"))
        self.assertEqual(A.project(ev(2, event="decide", kind="approve", detail={"pr": "o/r#12"}))["pr"], 12)

    def test_private_note_keeps_no_hash(self):
        p = A.project(ev(1, event="human_input", kind="notes", actor="shannon", text="yes"))
        self.assertTrue(p["private_text"])
        self.assertNotIn("text_sha", p)
        self.assertNotIn("text_sha", p)

    def test_other_channel_refused(self):
        with self.assertRaises(A.Invalid):
            A.project(ev(1, channel="blog"))

    def test_claims_check_keeps_counts_only(self):
        p = A.project(ev(1, event="check", gate="claims", detail={"sources": {"first_party": 3, "external": 1}}))
        self.assertEqual(p["claims"], {"first_party": 3, "external": 1, "model_only": 0})


class TestLog(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.log = os.path.join(self.d, "log.jsonl")

    def _src(self, evs):
        p = os.path.join(self.d, f"src{len(os.listdir(self.d))}.jsonl")
        with open(p, "w") as fh:
            fh.writelines(json.dumps(e) + "\n" for e in evs)
        return p

    def test_import_appends_new_ids_in_time_order_and_chains(self):
        self.assertEqual(A.import_events(self._src([ev(2, at="2026-11-21T00:00:00+00:00", text_sha=SHA),
                                                    ev(1, text_sha=SHA)]), self.log), 2)
        self.assertEqual(A.import_events(self._src([ev(1, text_sha=SHA), ev(3, text_sha=SHA)]), self.log), 1)
        lines = A.read_lines(self.log)
        self.assertEqual([json.loads(ln)["id"][-1] for ln in lines], ["1", "2", "3"])
        self.assertEqual(A.verify(lines), [])
        self.assertEqual(A.verify(lines, lines[:2]), [])

    def test_verify_catches_edit_delete_and_rewrite(self):
        A.import_events(self._src([ev(i, at=f"2026-11-2{i}T00:00:00+00:00", text_sha=SHA) for i in (1, 2, 3)]),
                        self.log)
        lines = A.read_lines(self.log)
        self.assertTrue(A.verify([lines[0], lines[2]]))                       # deleted
        self.assertTrue(A.verify([lines[0], lines[1].replace("claude", "shannon"), lines[2]]))   # edited
        self.assertTrue(A.verify(lines[1:], lines))                           # base not a prefix

    def test_verify_refuses_a_private_field(self):
        line = A.line_of({**A.project(ev(1, text_sha=SHA)), "note": "his words"}, A.GENESIS)
        self.assertIn("line 1: field 'note' is not public", A.verify([line]))


class TestWords(unittest.TestCase):
    def test_runs_go_to_the_earliest_source(self):
        his = "the factory pays for itself when the gates are boring"
        gen = "a model wrote this sentence about something else entirely today"
        cls = A.attribute_words(f"{his}. {gen}.", [(True, his), (False, gen)], all_recorded=False)
        self.assertEqual(set(cls[:10]), {"expressed"})
        self.assertEqual(set(cls[10:]), {"generated"})

    def test_unmatched_words_are_unattributed_when_generates_are_inferred(self):
        self.assertEqual(set(A.attribute_words("short new words", [], all_recorded=False)), {"unattributed"})


class TestPull(unittest.TestCase):
    def test_text_only_skips_binary_files_but_not_other_errors(self):
        def reader(path, paginate=False, raw=False):
            if path == "bad":
                raise UnicodeDecodeError("utf-8", b"\x92", 0, 1, "invalid start byte")
            return "ok"
        wrapped = A.text_only(reader)
        self.assertIsNone(wrapped("bad", raw=True))
        self.assertEqual(wrapped("good", raw=True), "ok")
        with self.assertRaises(UnicodeDecodeError):
            wrapped("bad")                                  # a JSON read that fails is a real error


class TestReport(unittest.TestCase):
    ART = "book:book/chapters/01-x/index.qmd"

    def test_chapter_metrics(self):
        gen_text = "one two three four five six seven eight"
        his_text = "nine ten eleven twelve thirteen fourteen"
        texts = {("c1", "book/chapters/01-x/index.qmd"): gen_text, ("c2", "book/chapters/01-x/index.qmd"): his_text}
        evs = [ev(1, commit="c1", text_sha=A.sha_of(gen_text)),
               ev(2, event="human_input", actor="shannon", kind="revision_note", commit="c2",
                  at="2026-11-21T00:00:00+00:00", text_sha=A.sha_of(his_text)),
               ev(3, event="human_input", actor="shannon", kind="notes", private_text=True),     # private note
               ev(4, commit="gone", text_sha=SHA),                                               # commit not here
               ev(5, event="decide", kind="approve", actor="shannon", pr="r#1"),
               ev(6, event="decide", kind="approve", actor="claude", pr="r#2")]
        rep = A.report(evs, [self.ART, "book:book/chapters/02-y/index.qmd"],
                       read_final=lambda a: f"{gen_text}\n{his_text}" if a == self.ART else None,
                       text_for=lambda c, p: texts.get((c, p)))
        c = rep["chapters"][self.ART]
        self.assertEqual(c["decided"], 0.5)
        self.assertEqual(c["sources"], {"rebuilt": 2, "private": 1, "missing_commit": 1, "hash_mismatch": 0})
        self.assertEqual(c["words"]["generated"], 0.5714)                   # 8 of 14
        self.assertEqual(c["words"]["expressed"], 0.4286)
        self.assertEqual(c["value_source"], {"first_party": 0, "external": 0, "unsourced": 0, "unclear": 0})
        self.assertIsNone(rep["chapters"]["book:book/chapters/02-y/index.qmd"]["words"])
        self.assertEqual(rep["book"]["words"], c["words"])

    def test_own_wording_maps_sentences_to_word_classes(self):
        final = "# Title\nThe gate ran 300 times. A model wrote 12 lines.\n"
        cls = ["generated"] + ["expressed"] * 5 + ["generated"] * 5          # title, his sentence, the model's
        share = A.own_wording(final, cls)
        self.assertEqual(share(2, "The gate ran 300 times."), 1.0)
        self.assertEqual(share(2, "A model wrote 12 lines."), 0.0)
        self.assertIsNone(share(9, "No such line."))

    def test_book_counts_one_decision_per_pr_action(self):
        evs = [ev(i, event="decide", kind="approve", actor="shannon", pr="r#1",
                  artifact=f"book:book/chapters/0{i}-x/index.qmd") for i in (1, 2, 3)]
        rep = A.report(evs, [], read_final=lambda a: None)
        self.assertEqual(rep["book"]["decisions"], 1)
        self.assertEqual(rep["book"]["decided"], 1.0)

    def test_gate_names_a_chapter_with_no_events(self):
        self.assertEqual(A.without_events([ev(1)], [self.ART, "book:book/chapters/13-new/index.qmd"]),
                         ["book:book/chapters/13-new/index.qmd"])

    def test_chapters_read_from_quarto(self):
        with tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False) as fh:
            fh.write("book:\n  chapters:\n    - index.qmd\n    - chapters/01-x/index.qmd\n")
        self.assertEqual(A.chapters(fh.name), [self.ART])


if __name__ == "__main__":
    unittest.main()
