import unittest

import agent
import model

ISSUE = {"number": 1, "title": "Add a greeting to the README", "state": "open",
         "body": "Append this line to `README.md`:\n\n> Hello from the fleet.\n",
         "assignees": [{"login": "implementer"}]}
PR = {"number": 2, "user": {"login": "implementer"}, "body": "Closes #1"}
FILES = [{"filename": "README.md"}]


class TestStubModel(unittest.TestCase):
    def test_appends_the_line(self):
        self.assertEqual(model.stub(ISSUE, lambda p: "# app\n"), {"README.md": "# app\nHello from the fleet.\n"})

    def test_adds_a_missing_newline_and_creates_a_file(self):
        self.assertEqual(model.stub(ISSUE, lambda p: "# app")["README.md"], "# app\nHello from the fleet.\n")
        self.assertEqual(model.stub(ISSUE, lambda p: None)["README.md"], "Hello from the fleet.\n")

    def test_refuses_what_it_cannot_do(self):
        with self.assertRaises(model.NoChange):
            model.stub({**ISSUE, "body": "make it better"}, lambda p: "")
        with self.assertRaises(model.NoChange):
            model.stub(ISSUE, lambda p: "Hello from the fleet.\n")


class TestClaim(unittest.TestCase):
    def test_oldest_free_issue(self):
        issues = [{"number": 3, "state": "open"}, {"number": 2, "state": "open", "assignees": [{"login": "x"}]},
                  {"number": 4, "state": "open", "pull_request": {}}, {"number": 5, "state": "open"}]
        self.assertEqual(agent.claimable(issues)["number"], 3)
        self.assertIsNone(agent.claimable(issues[1:3]))


class TestReview(unittest.TestCase):
    def test_approves_a_claimed_scoped_change(self):
        self.assertEqual(agent.review_findings(PR, ISSUE, FILES, "reviewer"), [])

    def test_never_approves_its_own_work(self):
        self.assertIn("I wrote this pull request, so I can't review it",
                      agent.review_findings(PR, ISSUE, FILES, "implementer"))

    def test_unclaimed_unlinked_and_stray_changes(self):
        self.assertTrue(agent.review_findings(PR, {**ISSUE, "assignees": []}, FILES, "reviewer"))
        self.assertTrue(agent.review_findings(PR, None, FILES, "reviewer"))
        self.assertTrue(agent.review_findings(PR, ISSUE, FILES + [{"filename": ".github/x.yml"}], "reviewer"))
        self.assertTrue(agent.review_findings(PR, ISSUE, [], "reviewer"))

    def test_closes(self):
        self.assertEqual(agent.closes("Closes #12\n"), 12)
        self.assertIsNone(agent.closes("see #12"))


class TestGrade(unittest.TestCase):
    REC = {"identity": "implementer", "pull_request": 2}

    def test_achieved_only_with_another_identitys_approval(self):
        ok = [{"user": {"login": "reviewer"}, "state": "APPROVED"}]
        self.assertEqual(agent.grade(self.REC, PR, ok)[0], "achieved")
        self.assertEqual(agent.grade(self.REC, PR, [{"user": {"login": "implementer"}, "state": "APPROVED"}])[0],
                         "not_achieved")
        self.assertEqual(agent.grade(self.REC, PR, [{"user": {"login": "reviewer"}, "state": "REQUEST_CHANGES"}])[0],
                         "not_achieved")
        self.assertEqual(agent.grade({**self.REC, "identity": "someone"}, PR, ok)[0], "not_achieved")

    def test_pick_record_by_issue_or_highest_number(self):
        recs = [{"issue": 3}, None, {"issue": 1}]
        self.assertEqual(agent.pick_record(recs, None), {"issue": 3})
        self.assertEqual(agent.pick_record(recs, "1"), {"issue": 1})
        self.assertIsNone(agent.pick_record(recs, "2"))

    def test_unknown_without_a_record(self):
        self.assertEqual(agent.grade(None, None, [])[0], "unknown")


class TestWorkspace(unittest.TestCase):
    def test_changes(self):
        self.assertEqual(agent.changes({"a": "1", "b": "2", "c": "3"}, {"a": "1", "b": "22", "d": "4"}),
                         [("update", "b", "22"), ("create", "d", "4"), ("delete", "c", None)])

    def test_prepare_edit_publish_share_a_workspace(self):
        import json, os, tempfile
        work = tempfile.mkdtemp()
        os.makedirs(os.path.join(work, "repo"))
        with open(os.path.join(work, "repo", "README.md"), "w") as fh:
            fh.write("# app\n")
        with open(os.path.join(work, "claim.json"), "w") as fh:
            json.dump(ISSUE, fh)
        agent.WORK = work
        try:
            os.environ["FAULT"] = "stray-file"
            agent.edit_stub()
        finally:
            os.environ.pop("FAULT")
        now = agent.snapshot(os.path.join(work, "repo"))
        self.assertEqual(now["README.md"], "# app\nHello from the fleet.\n")
        self.assertIn(agent.STRAY, now)

    def test_task_names_the_issue_and_forbids_publishing(self):
        t = model.task(ISSUE)
        self.assertIn("issue #1", t)
        self.assertIn("Don't commit", t)


if __name__ == "__main__":
    unittest.main()
