#!/usr/bin/env python3
"""Release report: each chapter's outcome grade, the book's reach, and the
author's review metrics for the period (issue 24).

Grades (docs/outcomes.md):
  not_achieved  an open `didnt-work` signal names the chapter, or the
                chapter's example failed its last CI run on main;
  achieved      the chapter's example passed its last CI run on main, or a
                `worked-for-me` signal names it, with no open `didnt-work`;
  unknown       no signal yet. Never assumed.

Review metrics, for pull requests merged in the period:
  - how many the author approved in a review, and how many merged without one;
  - minutes from a PR's last commit to its merge. GitHub doesn't record
    reading time, so this is a proxy; merges within FAST_MINUTES of the last
    commit are counted, so rubber-stamping shows up.

Stdlib only. Reads the GitHub API with GH_TOKEN. Anything it can't read is
reported as unknown, never as zero.

Usage: release_report.py --repo owner/name [--since YYYY-MM-DD] [--out FILE]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.request

CHAPTERS = [str(n) for n in range(1, 13)] + ["A", "B"]
# Chapters whose kind example runs in CI, mapped to the workflow job that proves it.
EXAMPLES = {"2": ("examples.yml", "fleet-on-kind")}
FAST_MINUTES = 5
CHAPTER_FIELD = re.compile(r"^### Chapter\s*\n+\s*(\S+)", re.M)


class Unreadable(RuntimeError):
    pass


def api(repo: str, path: str, token: str | None):
    url = f"https://api.github.com/repos/{repo}{path}"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json",
                                               **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        raise Unreadable(f"{path}: {exc}") from exc


def paged(repo: str, path: str, token: str | None, limit: int = 1000):
    out, page = [], 1
    sep = "&" if "?" in path else "?"
    while len(out) < limit:
        batch = api(repo, f"{path}{sep}per_page=100&page={page}", token)
        if not batch:
            break
        out.extend(batch)
        page += 1
    return out


def search_merged(repo: str, since: str, token: str | None) -> list[dict]:
    items, page = [], 1
    while True:
        q = f"repo:{repo}+is:pr+is:merged+merged:>={since}"
        req = urllib.request.Request(f"https://api.github.com/search/issues?q={q}&per_page=100&page={page}",
                                     headers={"Accept": "application/vnd.github+json",
                                              **({"Authorization": f"Bearer {token}"} if token else {})})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                batch = json.load(resp).get("items", [])
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise Unreadable(f"search: {exc}") from exc
        if not batch:
            return items
        items += batch
        page += 1


def chapter_of(issue: dict) -> str | None:
    m = CHAPTER_FIELD.search(issue.get("body") or "")
    return m.group(1) if m and m.group(1) in CHAPTERS else None


def grade(chapter: str, signals: list[dict], example_ok: bool | None) -> str:
    """signals: issues with labels and state. example_ok: last CI result, or None."""
    mine = [s for s in signals if chapter_of(s) == chapter]
    names = lambda s: {lab["name"] for lab in s.get("labels", [])}  # noqa: E731
    if example_ok is False or any("didnt-work" in names(s) and s["state"] == "open" for s in mine):
        return "not_achieved"
    if example_ok or any("worked-for-me" in names(s) for s in mine):
        return "achieved"
    return "unknown"


def _ts(s: str) -> dt.datetime:
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def review_metrics(prs: list[dict], owner: str) -> dict:
    """prs: merged PRs, each with `reviews` (list) and `last_commit_at` (ISO)."""
    approved = sum(1 for p in prs if any(r["user"]["login"] == owner and r["state"] == "APPROVED"
                                         for r in p["reviews"]))
    minutes = sorted((_ts(p["merged_at"]) - _ts(p["last_commit_at"])).total_seconds() / 60
                     for p in prs if p.get("last_commit_at"))
    median = minutes[len(minutes) // 2] if minutes else None
    return {"merged": len(prs), "approved_by_author": approved,
            "merged_without_author_review": len(prs) - approved,
            "median_minutes_commit_to_merge": None if median is None else round(median, 1),
            "fast_merges": sum(1 for m in minutes if m < FAST_MINUTES)}


def render(grades: dict, reach: dict, metrics: dict | None, since: str) -> str:
    lines = [f"## Chapter outcomes (docs/outcomes.md), as of {dt.date.today().isoformat()}", "",
             "| Chapter | Grade |", "|---|---|"]
    lines += [f"| {c} | {g} |" for c, g in grades.items()]
    lines += ["", "## Reach", ""]
    lines += [f"- {k}: {'unknown' if v is None else v}" for k, v in reach.items()]
    lines += ["", f"## Author review, pull requests merged since {since}", ""]
    if metrics is None:
        lines.append("- unknown (the pull requests could not be read)")
    else:
        lines += [
            f"- merged: {metrics['merged']}",
            f"- approved by the author in a review: {metrics['approved_by_author']}",
            f"- merged without an author review: {metrics['merged_without_author_review']}",
            f"- median minutes from last commit to merge: "
            f"{'unknown' if metrics['median_minutes_commit_to_merge'] is None else metrics['median_minutes_commit_to_merge']}",
            f"- merged within {FAST_MINUTES} minutes of the last commit: {metrics['fast_merges']}",
        ]
    return "\n".join(lines) + "\n"


def collect(repo: str, since: str, token: str | None) -> str:
    try:
        signals = [i for lab in ("worked-for-me", "didnt-work")
                   for i in paged(repo, f"/issues?state=all&labels={lab}", token)]
    except Unreadable as exc:
        print(f"::warning::reader signals unreadable: {exc}", file=sys.stderr)
        signals = []
    example = {}
    for ch, (wf, job) in EXAMPLES.items():
        try:
            runs = api(repo, f"/actions/workflows/{wf}/runs?branch=main&status=completed&per_page=1", token)
            run = (runs.get("workflow_runs") or [None])[0]
            example[ch] = None if run is None else run["conclusion"] == "success"
        except Unreadable as exc:
            print(f"::warning::example {job} unreadable: {exc}", file=sys.stderr)
            example[ch] = None
    grades = {c: grade(c, signals, example.get(c)) for c in CHAPTERS}

    reach = {"stars": None, "forks": None, "unique cloners (14 days)": None}
    try:
        meta = api(repo, "", token)
        reach["stars"], reach["forks"] = meta["stargazers_count"], meta["forks_count"]
    except Unreadable as exc:
        print(f"::warning::repo metadata unreadable: {exc}", file=sys.stderr)
    try:
        reach["unique cloners (14 days)"] = api(repo, "/traffic/clones", token)["uniques"]
    except (Unreadable, KeyError) as exc:
        print(f"::warning::clone traffic unreadable (needs push access): {exc}", file=sys.stderr)

    metrics = None
    try:
        owner = repo.split("/")[0]
        url_items = search_merged(repo, since, token)
        prs = []
        for it in url_items:
            n = it["number"]
            pr = api(repo, f"/pulls/{n}", token)
            commits = api(repo, f"/pulls/{n}/commits?per_page=100", token)
            prs.append({"merged_at": pr["merged_at"],
                        "last_commit_at": commits[-1]["commit"]["committer"]["date"] if commits else None,
                        "reviews": api(repo, f"/pulls/{n}/reviews?per_page=100", token)})
        metrics = review_metrics(prs, owner)
    except (Unreadable, KeyError, IndexError) as exc:
        print(f"::warning::review metrics unreadable: {exc}", file=sys.stderr)
    return render(grades, reach, metrics, since)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--since", default=(dt.date.today() - dt.timedelta(days=30)).isoformat(),
                    help="start of the review period (default: 30 days ago; release.yml passes the previous tag's date)")
    ap.add_argument("--out", default="-")
    a = ap.parse_args(argv)
    text = collect(a.repo, a.since, os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN"))
    if a.out == "-":
        sys.stdout.write(text)
    else:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
