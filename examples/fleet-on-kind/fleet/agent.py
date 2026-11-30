"""The fleet's steps. Each runs as its own Kubernetes Job, as its own Forgejo identity:

  seed         (factory)      create the repository, add the two agents, open the first issue
  implementer  (implementer)  claim an open unassigned issue, ask the model for a change, push it to a branch,
                              open a pull request, and write a run record with the outcome it intends
  reviewer     (reviewer)     review each open pull request it didn't write, against fixed rules
  check        (factory)      grade the run record: did one identity turn the issue into a pull request that
                              another identity approved? Exits 1 when not.

The code decides what happens next; the model only writes the change. Stdlib only.
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402

URL = os.environ.get("FORGEJO_URL", "http://forgejo:3000").rstrip("/")
REPO = os.environ.get("REPO", "factory/app")
ME = os.environ.get("IDENTITY", "")
RECORD = "fleet-run-record"            # marks the run record comment
INTENDED = "one identity turned issue #{n} into a pull request that a different identity approved"


def api(method: str, path: str, body=None, ok=(200, 201, 204)):
    req = urllib.request.Request(URL + "/api/v1" + path, method=method,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Authorization": f"token {os.environ['FORGEJO_TOKEN']}",
                                          "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        if exc.code in ok:
            return None
        raise RuntimeError(f"{method} {path}: HTTP {exc.code} {exc.read()[:300]!r}") from exc


def log(msg: str) -> None:
    print(f"[{ME or 'fleet'}] {msg}", flush=True)


# ------------------------------------------------------------------ pure rules (unit-tested)

def claimable(issues: list[dict]) -> dict | None:
    """The oldest open issue with no assignee and no pull request of its own."""
    free = [i for i in issues if i.get("state") == "open" and not i.get("assignees") and i.get("pull_request") is None]
    return min(free, key=lambda i: i["number"]) if free else None


def closes(body: str) -> int | None:
    m = re.search(r"\b(?:closes|fixes)\s+#(\d+)", body or "", re.I)
    return int(m.group(1)) if m else None


def review_findings(pr: dict, issue: dict | None, files: list[dict], me: str) -> list[str]:
    """Why the reviewer would not approve; [] means approve."""
    out = []
    author = pr["user"]["login"]
    if author == me:
        out.append("I wrote this pull request, so I can't review it")
    if issue is None:
        out.append("the body doesn't say which issue it closes (`Closes #N`)")
    else:
        if issue.get("state") != "open":
            out.append(f"issue #{issue['number']} isn't open")
        if author not in [a["login"] for a in issue.get("assignees") or []]:
            out.append(f"issue #{issue['number']} isn't assigned to the author, so it wasn't claimed")
        named = set(re.findall(r"`([\w./-]+)`", issue.get("body") or ""))
        stray = [f["filename"] for f in files if named and f["filename"] not in named]
        if stray:
            out.append(f"changes files the issue doesn't name: {', '.join(stray)}")
    if not files:
        out.append("changes no files")
    return out


def grade(record: dict | None, pr: dict | None, reviews: list[dict]) -> tuple[str, str]:
    """(achieved | not_achieved | unknown, why) for the run record's intended outcome."""
    if not record:
        return "unknown", "no run record"
    if not pr:
        return "not_achieved", "the pull request in the run record doesn't exist"
    author = pr["user"]["login"]
    if author != record.get("identity"):
        return "not_achieved", f"the pull request is by {author}, not the identity that claimed the issue"
    approvals = [r["user"]["login"] for r in reviews if r.get("state") == "APPROVED"]
    others = [a for a in approvals if a != author]
    if not others:
        return "not_achieved", "no approval from a different identity"
    return "achieved", f"pull request #{pr['number']} by {author}, approved by {', '.join(sorted(set(others)))}"


# ------------------------------------------------------------------ steps

def read_file(path: str, ref: str = "main") -> str | None:
    try:
        got = api("GET", f"/repos/{REPO}/contents/{path}?ref={ref}")
    except RuntimeError as exc:
        if "HTTP 404" in str(exc):
            return None
        raise
    return base64.b64decode(got["content"]).decode() if got and got.get("content") else None


def seed() -> None:
    owner, name = REPO.split("/")
    api("POST", "/user/repos", {"name": name, "auto_init": True, "default_branch": "main",
                                "readme": "Default", "private": False})
    for user in ("implementer", "reviewer"):
        api("PUT", f"/repos/{REPO}/collaborators/{user}", {"permission": "write"})
    issue = api("POST", f"/repos/{REPO}/issues", {
        "title": "Add a greeting to the README",
        "body": "Append this line to `README.md`:\n\n> Hello from the fleet.\n"})
    log(f"seeded {REPO} with issue #{issue['number']}")


def implementer() -> None:
    issue = claimable(api("GET", f"/repos/{REPO}/issues?state=open&type=issues&limit=50"))
    if not issue:
        log("nothing to claim")
        return
    n = issue["number"]
    api("PATCH", f"/repos/{REPO}/issues/{n}", {"assignees": [ME]})
    log(f"claimed issue #{n}: {issue['title']}")
    change = model.propose(issue, read_file)
    branch = f"{ME}/issue-{n}"
    files = []
    for path, content in sorted(change.items()):
        cur = api("GET", f"/repos/{REPO}/contents/{path}?ref=main", ok=(200, 404))
        files.append({"operation": "update" if cur else "create", "path": path,
                      "content": base64.b64encode(content.encode()).decode(), **({"sha": cur["sha"]} if cur else {})})
    api("POST", f"/repos/{REPO}/contents", {"branch": "main", "new_branch": branch, "files": files,
                                            "message": f"{issue['title']} (#{n})"})
    log(f"pushed {len(files)} file(s) to {branch}")
    pr = api("POST", f"/repos/{REPO}/pulls", {"base": "main", "head": branch, "title": issue["title"],
                                              "body": f"Closes #{n}\n\nWritten by {ME} with model "
                                                      f"`{os.environ.get('MODEL', 'stub')}`."})
    log(f"opened pull request #{pr['number']}")
    record = {"workflow": "issue-to-pr", "identity": ME, "issue": n, "pull_request": pr["number"],
              "model": os.environ.get("MODEL", "stub"), "intended_outcome": INTENDED.format(n=n)}
    api("POST", f"/repos/{REPO}/issues/{n}/comments",
        {"body": f"<!-- {RECORD} -->\nRun record\n```json\n{json.dumps(record, indent=1)}\n```"})
    log("wrote the run record")


def reviewer() -> None:
    for pr in api("GET", f"/repos/{REPO}/pulls?state=open&limit=50"):
        if pr["user"]["login"] == ME:
            continue
        if any(r["user"]["login"] == ME for r in api("GET", f"/repos/{REPO}/pulls/{pr['number']}/reviews") or []):
            continue
        n = closes(pr.get("body"))
        issue = api("GET", f"/repos/{REPO}/issues/{n}") if n else None
        files = api("GET", f"/repos/{REPO}/pulls/{pr['number']}/files") or []
        findings = review_findings(pr, issue, files, ME)
        event = "APPROVED" if not findings else "REQUEST_CHANGES"
        body = "Checked: the issue is claimed by the author, the change stays in the files it names." \
            if not findings else "\n".join(f"- {f}" for f in findings)
        api("POST", f"/repos/{REPO}/pulls/{pr['number']}/reviews", {"event": event, "body": body})
        log(f"pull request #{pr['number']}: {event}")


def check() -> None:
    records = []
    for issue in api("GET", f"/repos/{REPO}/issues?state=all&type=issues&limit=50"):
        for c in api("GET", f"/repos/{REPO}/issues/{issue['number']}/comments") or []:
            if f"<!-- {RECORD} -->" in c["body"]:
                m = re.search(r"```json\n(.*?)\n```", c["body"], re.S)
                records.append(json.loads(m.group(1)) if m else None)
    record = records[-1] if records else None
    pr = reviews = None
    if record:
        pr = api("GET", f"/repos/{REPO}/pulls/{record['pull_request']}", ok=(200, 404))
        reviews = api("GET", f"/repos/{REPO}/pulls/{record['pull_request']}/reviews") if pr else []
    result, why = grade(record, pr, reviews or [])
    print(json.dumps({"intended_outcome": (record or {}).get("intended_outcome"), "grade": result, "why": why}))
    if result != "achieved":
        sys.exit(1)


if __name__ == "__main__":
    {"seed": seed, "implementer": implementer, "reviewer": reviewer, "check": check}[sys.argv[1]]()
