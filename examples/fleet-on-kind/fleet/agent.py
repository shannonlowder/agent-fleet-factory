"""The fleet's steps. Each runs in a Kubernetes Job, as its own Forgejo identity:

  seed         (factory)      create the repository, add the two agents, open issue #1
  issue        (factory)      open one more issue (the failing run's; Forgejo shares numbers with pull requests)
  implementer  (implementer)  one pod, three containers:
      prepare      claim the oldest open unassigned issue, check out the repository, write the task
      edit-stub    the default edit step (MODEL=stub); MODEL=harness runs goose here instead
      publish      push what the edit step changed, open the pull request, write a run record with the
                   outcome it intends
  reviewer     (reviewer)     review each open pull request it didn't write, against fixed rules
  check        (factory)      grade a run record (ISSUE, else the latest): did one identity turn the issue into a
                              pull request that another identity approved? Exits 1 when not.

The code decides what happens next; the edit step only changes files. Stdlib only.
FAULT=stray-file makes edit-stub also write a file the issue doesn't name. Only `make negative` sets it, to prove
the reviewer and the check catch a bad change.
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import shutil
import sys
import tarfile
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model  # noqa: E402

URL = os.environ.get("FORGEJO_URL", "http://forgejo:3000").rstrip("/")
REPO = os.environ.get("REPO", "factory/app")
ME = os.environ.get("IDENTITY", "")
RECORD = "fleet-run-record"            # marks the run record comment
INTENDED = "one identity turned issue #{n} into a pull request that a different identity approved"
WORK = os.environ.get("WORK", "/work")
STRAY = "STRAY.md"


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


def pick_record(records: list[dict | None], issue: str | None) -> dict | None:
    """The run record for `issue`, or the one with the highest issue number (the API's list order isn't time)."""
    rs = [r for r in records if r and (not issue or str(r.get("issue")) == str(issue))]
    return max(rs, key=lambda r: int(r.get("issue") or 0)) if rs else None


# ------------------------------------------------------------------ steps

def seed() -> None:
    api("POST", "/user/repos", {"name": REPO.split("/")[1], "auto_init": True, "default_branch": "main",
                                "readme": "Default", "private": False})
    for user in ("implementer", "reviewer"):
        api("PUT", f"/repos/{REPO}/collaborators/{user}", {"permission": "write"})
    open_issue("Add a greeting to the README", "README.md", "Hello from the fleet.")


def open_issue(title: str, path: str, line: str) -> None:
    issue = api("POST", f"/repos/{REPO}/issues", {"title": title,
                                                  "body": f"Append this line to `{path}`:\n\n> {line}\n"})
    log(f"opened issue #{issue['number']} in {REPO}")


def new_issue() -> None:
    open_issue("Add a second line to the README", "README.md", "A second line.")


def wpath(*parts: str) -> str:
    return os.path.join(WORK, *parts)


def snapshot(root: str) -> dict[str, str]:
    """{relative path: text} of every file under root."""
    out = {}
    for d, _, names in os.walk(root):
        for name in names:
            full = os.path.join(d, name)
            with open(full, encoding="utf-8", errors="replace") as fh:
                out[os.path.relpath(full, root)] = fh.read()
    return out


def changes(base: dict[str, str], now: dict[str, str]) -> list[tuple[str, str, str | None]]:
    """[(operation, path, new content)] that turn base into now; operation is create, update or delete."""
    out = [("update" if p in base else "create", p, t) for p, t in sorted(now.items()) if base.get(p) != t]
    return out + [("delete", p, None) for p in sorted(base) if p not in now]


def prepare() -> None:
    issue = claimable(api("GET", f"/repos/{REPO}/issues?state=open&type=issues&limit=50"))
    if not issue:
        log("nothing to claim")
        return
    n = issue["number"]
    api("PATCH", f"/repos/{REPO}/issues/{n}", {"assignees": [ME]})
    log(f"claimed issue #{n}: {issue['title']}")
    req = urllib.request.Request(f"{URL}/api/v1/repos/{REPO}/archive/main.tar.gz",
                                 headers={"Authorization": f"token {os.environ['FORGEJO_TOKEN']}"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    for d in ("base", "repo"):
        shutil.rmtree(wpath(d), ignore_errors=True)
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            tar.extractall(wpath(d + ".tmp"), filter="data")
        top = os.listdir(wpath(d + ".tmp"))[0]                  # the archive holds one folder, the repo's name
        os.rename(wpath(d + ".tmp", top), wpath(d))
        os.rmdir(wpath(d + ".tmp"))
    with open(wpath("task.md"), "w", encoding="utf-8") as fh:
        fh.write(model.task(issue))
    with open(wpath("claim.json"), "w", encoding="utf-8") as fh:
        json.dump(issue, fh)
    os.chmod(WORK, 0o777)
    for d, dirs, files in os.walk(wpath("repo")):              # the edit step runs as another user
        for x in dirs + files:
            os.chmod(os.path.join(d, x), 0o777 if x in dirs else 0o666)
    os.chmod(wpath("repo"), 0o777)
    log(f"checked out {REPO} and wrote the task")


def claimed() -> dict | None:
    try:
        with open(wpath("claim.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return None


def edit_stub() -> None:
    issue = claimed()
    if not issue:
        return
    def read(path):
        try:
            with open(wpath("repo", path), encoding="utf-8") as fh:
                return fh.read()
        except FileNotFoundError:
            return None
    change = model.stub(issue, read)
    if os.environ.get("FAULT") == "stray-file":
        change[STRAY] = "A file the issue didn't ask for.\n"
    for path, text in change.items():
        os.makedirs(os.path.dirname(wpath("repo", path)) or wpath("repo"), exist_ok=True)
        with open(wpath("repo", path), "w", encoding="utf-8") as fh:
            fh.write(text)
    log(f"stub edited {', '.join(sorted(change))}")


def publish() -> None:
    issue = claimed()
    if not issue:
        return
    n, edit = issue["number"], os.environ.get("MODEL", "stub")
    todo = changes(snapshot(wpath("base")), snapshot(wpath("repo")))
    if not todo:
        api("POST", f"/repos/{REPO}/issues/{n}/comments", {"body": f"The edit step (`{edit}`) changed nothing."})
        raise SystemExit(f"issue #{n}: the edit step changed nothing")
    branch = f"{ME}/issue-{n}"
    files = []
    for op, path, text in todo:
        f = {"operation": op, "path": path}
        if op != "create":
            f["sha"] = api("GET", f"/repos/{REPO}/contents/{path}?ref=main")["sha"]
        if text is not None:
            f["content"] = base64.b64encode(text.encode()).decode()
        files.append(f)
    api("POST", f"/repos/{REPO}/contents", {"branch": "main", "new_branch": branch, "files": files,
                                            "message": f"{issue['title']} (#{n})"})
    log(f"pushed {len(files)} file(s) to {branch}")
    pr = api("POST", f"/repos/{REPO}/pulls", {"base": "main", "head": branch, "title": issue["title"],
                                              "body": f"Closes #{n}\n\nWritten by {ME}; edit step `{edit}`."})
    log(f"opened pull request #{pr['number']}")
    record = {"workflow": "issue-to-pr", "identity": ME, "issue": n, "pull_request": pr["number"], "edit": edit,
              "model": os.environ.get("GOOSE_MODEL") if edit == "harness" else None,
              "intended_outcome": INTENDED.format(n=n)}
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
    record = pick_record(records, os.environ.get("ISSUE"))
    pr = reviews = None
    if record:
        pr = api("GET", f"/repos/{REPO}/pulls/{record['pull_request']}", ok=(200, 404))
        reviews = api("GET", f"/repos/{REPO}/pulls/{record['pull_request']}/reviews") if pr else []
    result, why = grade(record, pr, reviews or [])
    print(json.dumps({"issue": (record or {}).get("issue"), "intended_outcome": (record or {}).get("intended_outcome"),
                      "grade": result, "why": why}))
    if result != "achieved":
        sys.exit(1)


if __name__ == "__main__":
    {"seed": seed, "issue": new_issue, "prepare": prepare, "edit-stub": edit_stub, "publish": publish,
     "reviewer": reviewer, "check": check}[sys.argv[1]]()
