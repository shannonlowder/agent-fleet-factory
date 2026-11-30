#!/usr/bin/env python3
"""Where each claim in a chapter gets its value (issue 92): first-party, external, unsourced, or unclear.

Deterministic rules, no model, so anyone can rerun them and dispute a line. It's measurement only: nothing here
holds a chapter back.

A CLAIM is a sentence or list item of prose with something checkable in it: a number, a quotation, a CVE id, or
a sourcing mark (docs/sourcing.md). Headings, code, callouts, the References section and lines tagged `[LAB n]`,
`[RESEARCH]`, `[PLAN]` or `[VERIFY]` (open questions, not claims) are skipped.

Each claim gets the first class whose rule matches:
  external     marked official, or cites a link outside the author's own repositories, or a source page or paper
  first_party  marked observed; the author's own words ("Shannon", "I", "we", his interview); our fleet's data; a
               link into the author's own repositories or issues
  unsourced    marked inferred, or nothing in the sentence says where it comes from
  unclear      only a bare source-discussion number like "(03)": that discussion holds both the source's text and
               the author's answers, so the rules can't tell which one the claim rests on

An unsourced claim takes the class of the nearest sourced sentence before it in the same block (a paragraph, or a
lead-in line and its list): a line that cites a study, then a list of what the study found.

`unclear` keeps the figure honest. A reader who resolves one can say so in an issue.

Joined to the authorship ledger (scripts/authorship.py): an unsourced claim whose words are mostly the author's own
wording is first-party, because he wrote it from his own experience. Run alone, this script can't see the ledger,
so such claims stay unsourced here; the report applies the join.

  claims.py CHAPTER.qmd [--json]     list the claims and their classes
"""
from __future__ import annotations

import argparse
import json
import re
import sys

CLASSES = ("first_party", "external", "unsourced", "unclear")
OPEN_TAG = re.compile(r"`?\[(?:LAB \d+|LAB n|RESEARCH|PLAN|VERIFY)\]`?")
OWN = re.compile(r"github\.com/shannonlowder/|forgejo\.|`vault:|vault: |notes repo", re.I)
LINK = re.compile(r"https?://[^\s)>\]]+")
QUOTE = re.compile(r"[\"“][^\"”]{12,}[\"”]")
CVE = re.compile(r"\bCVE-\d{4}-\d+")
DISCUSSION = re.compile(r"\((\d{2}[a-z]?)(?:,\s*([^)]*))?\)")
# Numbers that are references, not quantities: issue and PR numbers, discussion refs, chapter and lab numbers,
# ISO dates (a date says when, it isn't the claim), arXiv ids, version numbers.
NOT_A_QUANTITY = re.compile(
    r"#\d+|\b(?:issues?|PRs?|pull requests?|chapters?|ch|labs?|sources?|discussions?|tier|v)\s*\d+(?:[–-]\d+)?"
    r"|\(\d{2}[a-z]?(?:,[^)]*)?\)|\d{4}-\d{2}-\d{2}|arXiv \S+|\d+(?:\.\d+){2,}|\b\d{2}[–-]\d{2}\b", re.I)
OFFICIAL = re.compile(r"\*official\*|[;(,]\s*official\b|\bsource page\b|\barXiv\b|\(\w[^)]*\d{4}\)", re.I)
OBSERVED = re.compile(r"\*observed\*|[;(,]\s*observed\b|\bour fleet\b|\bin the fleet\b|\bwe (?:measured|saw|ran)\b|\binterview\b"
                      r"|\b(?:Shannon|I|we)\b(?:'s)?", re.I)
INFERRED = re.compile(r"\*inferred\*|[;(,]\s*inferred\b", re.I)


ABBREV = re.compile(r"\b(?:ed|eds|e\.g|i\.e|vs|p|pp|no|vol|fig|cf|al|etc)\.$", re.I)


def sentences(line: str) -> list[str]:
    """Split a line into sentences, but not after an abbreviation such as "2nd ed." or "e.g."."""
    out = []
    for part in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“*])", line):
        if out and ABBREV.search(out[-1]):
            out[-1] += " " + part
        else:
            out.append(part)
    return [x.strip() for x in out if x.strip()]


def units(text: str) -> list[tuple[int, str, int]]:
    """(line number, sentence, block) for every prose sentence or list item worth reading as a possible claim.
    A block is a run of non-blank lines: a paragraph, or a lead-in line and the list under it."""
    out, fence, callout, refs, block = [], False, 0, False, 0
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            block += 1
        if line.startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        if line.startswith(":::"):
            callout += 1 if re.match(r":::\s*\{", line) else -1
            callout = max(callout, 0)
            continue
        if callout or not line or line.startswith("<!--"):
            continue
        if re.match(r"^(?:-\s+)?[a-z][\w.-]*:(?:\s|$)|^(?:-\s+)?[{}\[\]]", line):    # an unfenced YAML or JSON listing
            continue
        if line.startswith("#"):
            refs = bool(re.match(r"#+\s*(References|Placeholders)\b", line, re.I))
            continue
        if refs or OPEN_TAG.search(line):
            continue
        line = re.sub(r"^(?:[-*+]|\d+\.)\s+", "", line)
        out += [(n, s, block) for s in sentences(line)]
    return out


def is_claim(s: str) -> bool:
    plain = NOT_A_QUANTITY.sub(" ", re.sub(r"`[^`]*`", " ", LINK.sub(" ", s)))
    return bool(re.search(r"\d", plain) or QUOTE.search(s) or CVE.search(s)
                or OFFICIAL.search(s) or INFERRED.search(s) or re.search(r"\*observed\*", s))


def classify(s: str) -> tuple[str, str]:
    """(class, the rule that decided it)."""
    if re.search(r"\*official\*|[;(,]\s*official\b", s, re.I):
        return "external", "marked official"
    if re.search(r"\*observed\*|[;(,]\s*observed\b", s, re.I):
        return "first_party", "marked observed"
    if INFERRED.search(s):
        return "unsourced", "marked inferred"
    links = LINK.findall(s)
    if any(not OWN.search(u) for u in links):
        return "external", "links outside the author's repositories"
    if OFFICIAL.search(s):
        return "external", "cites a source page or paper"
    if OWN.search(s):
        return "first_party", "points into the author's repositories or notes"
    if OBSERVED.search(s):
        return "first_party", "the author's own words or the fleet's data"
    d = DISCUSSION.search(s)
    if d:
        return "unclear", f"only a source-discussion number ({d.group(1)})"
    return "unsourced", "nothing says where it comes from"


SOURCED = ("marked official", "marked observed", "links outside the author's repositories",
           "cites a source page or paper", "points into the author's repositories or notes")


OWN_WORDING = 0.5        # an unsourced claim at least this much in the author's own wording is first-party
OWN_RULE = "the author's own wording (authorship ledger)"


def claims(text: str, own_share=None) -> list[dict]:
    """Every claim with its class. An unsourced claim inherits the source of the nearest sourced sentence before it
    in the same block: a lead line that cites a study, then a list of what the study found.

    own_share(line, sentence) -> the share of the sentence's words the authorship ledger classes as the author's
    own wording (`expressed`), or None when it can't tell. A still-unsourced claim with a share of at least
    OWN_WORDING is first-party: he wrote it himself, so it reports his experience. Only unsourced claims move;
    a sourced or unclear claim never does."""
    out, last = [], {}                      # last: block -> the latest sourced class seen in it
    for n, s, b in units(text):
        c, r = classify(s)
        if r in SOURCED:
            last[b] = c
        elif c == "unsourced" and r.startswith("nothing") and b in last:
            c, r = last[b], "follows a sourced sentence in the same block"
        if not is_claim(s):
            continue
        if c == "unsourced" and r.startswith("nothing") and own_share:
            share = own_share(n, s)
            if share is not None and share >= OWN_WORDING:
                c, r = "first_party", OWN_RULE
        out.append({"line": n, "class": c, "rule": r, "text": s[:160]})
    return out


def counts(text: str, own_share=None) -> dict[str, int]:
    out = {c: 0 for c in CLASSES}
    for c in claims(text, own_share):
        out[c["class"]] += 1
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("chapter")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    with open(a.chapter, encoding="utf-8") as fh:
        found = claims(fh.read())
    if a.json:
        print(json.dumps(found, indent=1))
    else:
        for c in found:
            print(f"{c['line']:>4}  {c['class']:<11}  {c['rule']:<48}  {c['text']}")
        print({k: sum(c["class"] == k for c in found) for k in CLASSES})
    return 0


if __name__ == "__main__":
    sys.exit(main())
