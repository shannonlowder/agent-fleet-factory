"""What writes the change. The implementer's pod has three containers, and only the middle one is chosen here:

  prepare  (code)   claim the issue, check out the repository into /work/repo, write the task to /work/task.md
  edit     (MODEL)  change files in /work/repo, nothing else
  publish  (code)   push what changed, open the pull request, write the run record

MODEL=stub (default) runs `agent.py edit-stub`, defined here. It isn't a model: it applies the change the issue
spells out ("Append this line to `PATH`:" followed by a quoted line). CI uses it, so a run proves the fleet's
control flow without an API key, a bill, or a model's day-to-day variation.

MODEL=harness runs goose (an off-the-shelf coding agent; see HARNESS.md) in its own container, against a local
model. It gets the same task and the same checkout, and nothing it does reaches the forge except the files it
leaves changed in /work/repo.
"""
from __future__ import annotations

import re

APPEND = re.compile(r"Append this line to `(?P<path>[^`]+)`:\s*\n+\s*>\s*(?P<line>.+)", re.I)


class NoChange(RuntimeError):
    """The stub couldn't turn the issue into a change."""


def stub(issue: dict, read_file) -> dict[str, str]:
    """{path: new full content} for an 'Append this line to `PATH`:' issue. read_file(path) -> text or None."""
    m = APPEND.search(issue.get("body") or "")
    if not m:
        raise NoChange("the stub only handles 'Append this line to `PATH`:' issues")
    path, line = m.group("path").strip(), m.group("line").strip()
    current = read_file(path) or ""
    if line in current.splitlines():
        raise NoChange(f"{path} already has that line")
    sep = "" if not current or current.endswith("\n") else "\n"
    return {path: f"{current}{sep}{line}\n"}


def task(issue: dict) -> str:
    """The instructions the edit step gets, the same for the stub and for a harness."""
    return (f"Implement issue #{issue['number']} in this repository: {issue['title']}\n\n"
            f"{issue.get('body') or ''}\n\n"
            "Edit the files in the current directory to do exactly what the issue asks and nothing else. "
            "Don't commit, push, or open anything; another step publishes your changes.\n")
