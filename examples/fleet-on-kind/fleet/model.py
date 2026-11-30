"""The model the implementer asks for a change. Two choices, set by MODEL:

  stub    (default) Deterministic and offline. It isn't a model: it applies the change the issue spells out
          ("Append this line to `PATH`:" followed by a quoted line). CI uses it, so the run proves the fleet's
          control flow without an API key, a bill, or a model's day-to-day variation.
  openai  Any OpenAI-compatible chat endpoint (a local Ollama at http://host:11434/v1, or a hosted one), from
          MODEL_BASE_URL, MODEL_NAME and MODEL_API_KEY. Not run in CI.

propose(issue, read_file) returns {path: new full content}. read_file(path) returns the file's current text
or None.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

APPEND = re.compile(r"Append this line to `(?P<path>[^`]+)`:\s*\n+\s*>\s*(?P<line>.+)", re.I)


class NoChange(RuntimeError):
    """The model couldn't turn the issue into a change."""


def propose(issue: dict, read_file) -> dict[str, str]:
    kind = os.environ.get("MODEL", "stub")
    if kind == "stub":
        return stub(issue, read_file)
    if kind == "openai":
        return openai_compatible(issue, read_file)
    raise NoChange(f"unknown MODEL {kind!r}")


def stub(issue: dict, read_file) -> dict[str, str]:
    m = APPEND.search(issue.get("body") or "")
    if not m:
        raise NoChange("the stub only handles 'Append this line to `PATH`:' issues")
    path, line = m.group("path").strip(), m.group("line").strip()
    current = read_file(path) or ""
    if line in current.splitlines():
        raise NoChange(f"{path} already has that line")
    sep = "" if not current or current.endswith("\n") else "\n"
    return {path: f"{current}{sep}{line}\n"}


def openai_compatible(issue: dict, read_file) -> dict[str, str]:
    paths = sorted(set(re.findall(r"`([\w./-]+\.\w+)`", issue.get("body") or ""))) or ["README.md"]
    files = {p: read_file(p) or "" for p in paths}
    prompt = (
        "You implement one issue. Reply with only a JSON object mapping each file path you change to its new "
        "full content. Change nothing the issue doesn't ask for.\n\n"
        f"Issue #{issue['number']}: {issue['title']}\n{issue.get('body') or ''}\n\nCurrent files:\n"
        + "\n".join(f"--- {p}\n{t}" for p, t in files.items())
    )
    req = urllib.request.Request(
        os.environ["MODEL_BASE_URL"].rstrip("/") + "/chat/completions",
        data=json.dumps({"model": os.environ["MODEL_NAME"], "temperature": 0,
                         "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {os.environ['MODEL_API_KEY']}"} if os.environ.get("MODEL_API_KEY") else {})})
    with urllib.request.urlopen(req, timeout=120) as resp:
        text = json.load(resp)["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", text, re.S)
    try:
        change = json.loads(m.group(0)) if m else None
    except ValueError:
        change = None
    if not isinstance(change, dict) or not change or not all(isinstance(v, str) for v in change.values()):
        raise NoChange("the model's reply wasn't a JSON object of path -> content")
    return change
