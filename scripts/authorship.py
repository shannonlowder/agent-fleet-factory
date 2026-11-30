#!/usr/bin/env python3
"""Authorship ledger for the book: who decided, whose words survive, where each claim's value came from (issue 8).

`authorship/log.jsonl` is the public copy of the book's events from the author's private authorship ledger.
It works like `.coverage`. Each line is one event:

  human_input  the author's text (a revision he committed, or a note)
  generate     a model's text (a commit with an agent Co-Authored-By trailer, or by a non-human author)
  decide       approve, reject or feedback on a pull request, or a decision from the author's own messages
  check        a gate's result (for example a claims check)
  publish      a release

A line carries no text. For a commit it holds the commit and the sha256 of the lines it added, so anyone can
rebuild that text from git and check it against the hash. The author's notes and messages stay private: their
lines say `private_text` and carry no hash (a short message could be guessed from one), so figures that depend
on them can't be recomputed here, and the report says which ones they are.

A decision Claude carried out on the author's instruction is his, relayed: `actor` shannon, `relayed_by`
claude, `link` inferred. The report counts those separately (`decisions_relayed`).

The log is append-only and hash-chained: each line's `prev` is the sha256 of the line before it, so an edit,
deletion or reordering shows up in `verify`.

  authorship.py pull --emitter-dir DIR [--branch main]
      Run the author's private emitter (book_emit.py) and append its new events. Run it on a branch before
      opening a pull request that adds a chapter, so the gate passes; merges are recorded by the next pull.
  authorship.py import EVENTS.jsonl [--log authorship/log.jsonl]
      Append events from the private ledger (full events: Bronze or book_emit's plan). Each is projected to the
      public fields first, and an id already in the log is skipped.
  authorship.py verify [--base REF]
      Check the hash chain. With --base, also check that the log at REF is a prefix of this one (append-only).
  authorship.py gate
      Exit 1 when a chapter listed in book/_quarto.yml has no events.
  authorship.py report [--out authorship/report.json]
      Per chapter and for the whole book (like coverage.xml):
        decided      the share of decisions the author made (recorded `decide` events)
        words        each word of the chapter as it is now: expressed (the author's wording), paraphrased,
                     generated, or unattributed. The four sum to 1. Never quote `expressed` alone.
        value_source how many claims are first-party, external, unsourced or unclear (scripts/claims.py, rerun on
                     every build from the chapter's text)
      Null means not measurable, never zero.

The word scoring is a copy of the private ledger's `attribute_words` (metric_version 4, MIN_RUN 6), run on the
texts that can be rebuilt from git. Stdlib only.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claims as claims_mod  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "authorship", "log.jsonl")
QUARTO = os.path.join(ROOT, "book", "_quarto.yml")
GENESIS = "0" * 64
METRIC = "book-public-1"   # bump when a figure's meaning changes

EVENTS = {"human_input", "generate", "decide", "check", "publish"}
HUMANS = {"shannon"}
# The public fields. Everything else in a private event (text, notes, the messages a decision carried out,
# session ids, review bodies) stays private.
TOP = ("id", "at", "artifact", "event", "kind", "actor", "link", "model", "gate", "pass", "text_sha", "final_sha")
DETAIL = ("commit", "pr", "relayed_by", "rule", "attached_by")
SHA = re.compile(r"^[0-9a-f]{64}$")


class Invalid(ValueError):
    pass


def sha_of(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ the log

def read_lines(path: str) -> list[str]:
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8", newline="") as fh:
        return [ln.rstrip("\n") for ln in fh if ln.strip()]


def load(path: str = LOG) -> list[dict]:
    return [json.loads(ln) for ln in read_lines(path)]


def project(ev: dict) -> dict:
    """A private event, reduced to the public fields. Text becomes its sha256."""
    if ev.get("channel") not in (None, "book"):
        raise Invalid(f"{ev.get('id')}: channel {ev.get('channel')!r} is not the book")
    out = {k: ev[k] for k in TOP if ev.get(k) is not None}
    if ev.get("text") is not None:                       # book_emit's plan holds the text and names its field
        out[ev.get("text_field") or "text_sha"] = sha_of(ev["text"])
    detail = ev.get("detail") or {}
    out.update({k: detail[k] for k in DETAIL if detail.get(k) is not None})
    if "pr" in out:                                      # "owner/repo#12" on a decision, 12 on a commit
        out["pr"] = int(str(out["pr"]).rsplit("#", 1)[-1])
    if out.get("event") == "human_input" and not out.get("commit"):
        # A private note or message. A short one ("yes", "keep it") could be recovered from its hash by
        # guessing, so its hash stays in the private ledger.
        out.pop("text_sha", None)
        out["private_text"] = True
    if ev.get("event") == "check" and ev.get("gate") == "claims" and isinstance(detail.get("sources"), dict):
        out["claims"] = {k: int(detail["sources"].get(k) or 0) for k in ("first_party", "external", "model_only")}
    if ev.get("inputs"):
        out["inputs"] = len(ev["inputs"])                # how many notes it carried out, not what they said
    missing = {"id", "at", "artifact", "event", "actor", "link"} - out.keys()
    if missing:
        raise Invalid(f"{ev.get('id')}: missing {sorted(missing)}")
    if out["event"] not in EVENTS:
        raise Invalid(f"{out['id']}: event {out['event']!r}")
    for k in ("text_sha", "final_sha"):
        if k in out and not SHA.match(out[k]):
            raise Invalid(f"{out['id']}: {k} is not a sha256")
    return out


PUBLIC = set(TOP) | set(DETAIL) | {"claims", "inputs", "private_text", "prev"}


def public_problems(ev: dict) -> list[str]:
    """Why a log line is not a public event: a private field, a missing field, or a bad hash."""
    out = [f"field {k!r} is not public" for k in sorted(ev.keys() - PUBLIC)]
    out += [f"missing {k!r}" for k in ("id", "at", "artifact", "event", "actor", "link") if k not in ev]
    if ev.get("event") not in EVENTS:
        out.append(f"event {ev.get('event')!r}")
    out += [f"{k} is not a sha256" for k in ("text_sha", "final_sha") if k in ev and not SHA.match(str(ev[k]))]
    return out


def line_of(ev: dict, prev: str) -> str:
    return json.dumps({**ev, "prev": prev}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def import_events(src: str, log: str = LOG) -> int:
    """Append the new events of `src` (jsonl) to `log`, oldest first. Returns how many were added."""
    with open(src, encoding="utf-8") as fh:
        return append([json.loads(raw) for raw in fh if raw.strip()], log)


def append(private_events: list[dict], log: str = LOG) -> int:
    lines = read_lines(log)
    seen = {json.loads(ln)["id"] for ln in lines}
    prev = sha_of(lines[-1]) if lines else GENESIS
    new = []
    for raw in private_events:
        ev = project(raw)
        if ev["id"] not in seen:
            seen.add(ev["id"])
            new.append(ev)
    new.sort(key=lambda e: (e["at"], e["id"]))
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, "a", encoding="utf-8") as fh:
        for ev in new:
            ln = line_of(ev, prev)
            fh.write(ln + "\n")
            prev = sha_of(ln)
    return len(new)


def text_only(gh_json):
    """Wrap the emitter's GitHub reader so a file that isn't UTF-8 text (compiled bytecode, an image) counts as
    having no text, like a missing file, instead of crashing the whole pull. Authorship is about prose and code."""
    def wrapped(path, *args, **kwargs):
        try:
            return gh_json(path, *args, **kwargs)
        except UnicodeDecodeError:
            if kwargs.get("raw") or (len(args) > 1 and args[1]):
                print(f"skipped, not UTF-8 text: {path.split('?')[0]}", file=sys.stderr)
                return None
            raise
    return wrapped


def pull(emitter_dir: str, branch: str = "main", log: str = LOG, repo: str = "shannonlowder/agent-fleet-factory") -> int:
    """Run the author's private emitter (book_emit.py in `emitter_dir`) and append its events, projected.

    The emitter reads this repository on GitHub plus the author's local Claude sessions. Its events hold text;
    they are projected here in memory and nothing with text is written."""
    sys.path.insert(0, os.path.abspath(os.path.expanduser(emitter_dir)))
    import backfill_screen  # noqa: E402  (private, in emitter_dir)
    import book_emit  # noqa: E402
    book_emit.gh_json = text_only(book_emit.gh_json)
    bundle = book_emit.fetch(repo, branch)
    sessions = book_emit.book_sessions(repo, ["~/.claude/projects"], book_emit.earliest_action(bundle))
    events, _ignored, _warnings, _gaps = book_emit.plan(bundle, ["shannonlowder"], [], sessions=sessions,
                                                        screen=backfill_screen.screen)
    return append(events, log)


def verify(lines: list[str], base_lines: list[str] | None = None) -> list[str]:
    """Problems with the log, or [] when the chain holds (and `base_lines` is a prefix of it)."""
    errs, prev, ids = [], GENESIS, set()
    for n, ln in enumerate(lines, 1):
        try:
            ev = json.loads(ln)
        except ValueError:
            errs.append(f"line {n}: not JSON")
            continue
        if ev.get("prev") != prev:
            errs.append(f"line {n}: prev does not match the line before (edited, deleted or reordered)")
        if ev.get("id") in ids:
            errs.append(f"line {n}: duplicate id {ev.get('id')}")
        ids.add(ev.get("id"))
        for problem in public_problems(ev):
            errs.append(f"line {n}: {problem}")
        prev = sha_of(ln)
    if base_lines is not None and lines[:len(base_lines)] != base_lines:
        errs.append("the log is not append-only: a line from the base branch changed or went missing")
    return errs


# ------------------------------------------------------------------ chapters and git

def without_events(events: list[dict], arts: list[str]) -> list[str]:
    have = {e["artifact"] for e in events}
    return [a for a in arts if a not in have]


def chapters(quarto: str = QUARTO) -> list[str]:
    """Artifact ids (`book:book/chapters/<slug>/index.qmd`) of the chapters listed in _quarto.yml."""
    with open(quarto, encoding="utf-8") as fh:
        paths = re.findall(r"^\s*-\s*(chapters/\S+\.qmd)\s*$", fh.read(), re.M)
    return [f"book:book/{p}" for p in paths]


def git(*args: str) -> str | None:
    r = subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def added_text(commit: str, path: str) -> str | None:
    """The lines `commit` added to `path`, blanks dropped, as the private ledger stores them; None if unknown."""
    if git("cat-file", "-e", f"{commit}^{{commit}}") is None:
        return None
    parents = (git("rev-list", "--parents", "-n", "1", commit) or "").split()[1:]
    if parents:
        diff = git("diff", "--no-color", "--no-ext-diff", "-U3", parents[0], commit, "--", path)
    else:
        diff = git("show", "--no-color", "--format=", "-U3", commit, "--", path)
    if diff is None:
        return None
    lines = [ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++") and ln[1:].strip()]
    return "\n".join(lines) or None


# ------------------------------------------------------------------ word scoring (copy of the private ledger's)

MIN_RUN = 6                    # calibrated on unrelated pre-AI posts: ~1% median noise at runs of >= 6 words
WORD_CLASSES = ("expressed", "paraphrased", "generated", "unattributed")
PARAPHRASE_MIN_CONTENT = 4
PARAPHRASE_OVERLAP = 0.85
STOP = frozenset("""about above after again against also because been before being between both could did does
doing down during each from further have having here hers herself himself into itself just more most myself
once only other ours ourselves over same should some such than that their theirs them themselves then there
these they this those through under until very want was were what when where which while whom will with
would your yours yourself yourselves""".split())


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", text.lower())


def content_words(ws):
    return [w for w in ws if len(w) > 3 and w not in STOP]


def sentence_spans(text: str):
    spans, pos = [], 0
    for part in re.split(r"(?<=[.!?])\s+|\n+", text):
        n = len(words(part))
        if n:
            spans.append((pos, pos + n))
            pos += n
    return spans


def attribute_words(final: str, sources: list[tuple[bool, str]], all_recorded: bool) -> list[str]:
    """Class of each word of `final`. `sources` is [(is_human, text)], earliest first.

    1. A run of >= MIN_RUN words that also sits in a source belongs to the earliest source holding it.
    2. A word in no run is expressed when every generate was recorded, else unattributed.
    3. A sentence whose content words overlap the author's own input by PARAPHRASE_OVERLAP is paraphrased,
       unless its words are already expressed. Draft text he quoted back doesn't count as his wording."""
    f = words(final)
    cls = [None] * len(f)
    for is_human, text in sources:
        for blk in difflib.SequenceMatcher(None, words(text), f, autojunk=False).get_matching_blocks():
            if blk.size >= MIN_RUN:
                for i in range(blk.b, blk.b + blk.size):
                    if cls[i] is None:
                        cls[i] = "expressed" if is_human else "generated"
    rest = "expressed" if all_recorded else "unattributed"
    cls = [c or rest for c in cls]
    vocab = set()
    for k, (is_human, text) in enumerate(sources):
        if not is_human:
            continue
        iw, quoted = words(text), set()
        for _, earlier in (x for x in sources[:k] if not x[0]):
            for blk in difflib.SequenceMatcher(None, words(earlier), iw, autojunk=False).get_matching_blocks():
                if blk.size >= MIN_RUN:
                    quoted.update(range(blk.b, blk.b + blk.size))
        vocab.update(content_words(w for i, w in enumerate(iw) if i not in quoted))
    if vocab:
        for a, b in sentence_spans(final):
            cw = content_words(f[a:b])
            if len(cw) >= PARAPHRASE_MIN_CONTENT and sum(w in vocab for w in cw) / len(cw) >= PARAPHRASE_OVERLAP:
                for i in range(a, b):
                    if cls[i] != "expressed":
                        cls[i] = "paraphrased"
    return cls


# ------------------------------------------------------------------ the report

def decided(decides: list[dict]) -> float | None:
    return round(sum(e["actor"] in HUMANS for e in decides) / len(decides), 4) if decides else None


def chapter_metrics(art: str, evs: list[dict], final: str | None, text_for=added_text) -> dict:
    evs = sorted(evs, key=lambda e: e["at"])
    decides = [e for e in evs if e["event"] == "decide"]
    m = {"artifact": art, "events": dict(sorted(Counter(e["event"] for e in evs).items())),
         "decided": decided(decides), "decisions": len(decides),
         "decisions_relayed": sum(1 for e in decides if e.get("relayed_by")), "words": None, "final_words": None,
         "value_source": None,
         "sources": {"rebuilt": 0, "private": 0, "missing_commit": 0, "hash_mismatch": 0}}
    path = art.split(":", 1)[1]
    srcs, gens = [], []
    for e in evs:
        if e["event"] not in ("generate", "human_input"):
            continue
        if e["event"] == "generate":
            gens.append(e)
        if e.get("private_text") or not e.get("commit"):
            m["sources"]["private"] += 1                 # a note or message: its text isn't in this repo
            continue
        text = text_for(e["commit"], path)
        if text is None:
            m["sources"]["missing_commit"] += 1
        elif sha_of(text) != e["text_sha"]:
            m["sources"]["hash_mismatch"] += 1
        else:
            m["sources"]["rebuilt"] += 1
            srcs.append((e["at"], e["event"] != "human_input", e["event"] == "human_input" and e["actor"] in HUMANS,
                         text))
    if final:
        fw = len(words(final))
        m["final_words"] = fw
        if fw and srcs:
            srcs.sort(key=lambda s: (s[0], s[1]))
            cls = attribute_words(final, [(h, t) for _, _, h, t in srcs],
                                  bool(gens) and all(g["link"] == "recorded" for g in gens))
            m["words"] = {k: round(cls.count(k) / fw, 4) for k in WORD_CLASSES}
            m["value_source"] = claims_mod.counts(final, own_wording(final, cls))
        else:
            m["value_source"] = claims_mod.counts(final)
    return m


def own_wording(final: str, cls: list[str]):
    """own_share(line, sentence) for claims.claims: the share of the sentence's words classed `expressed`.
    words() never joins tokens across a newline, so each line's words are a contiguous run of the final's words."""
    starts, pos = {}, 0
    for n, line in enumerate(final.splitlines(), 1):
        starts[n] = pos
        pos += len(words(line))
    lines = final.splitlines()

    def share(n: int, sentence: str) -> float | None:
        if n not in starts:
            return None
        lw, sw = words(lines[n - 1]), words(sentence)
        for i in range(len(lw) - len(sw) + 1):
            if sw and lw[i:i + len(sw)] == sw:
                part = cls[starts[n] + i:starts[n] + i + len(sw)]
                return part.count("expressed") / len(part)
        return None
    return share


def report(events: list[dict], arts: list[str], read_final=None, text_for=added_text) -> dict:
    def _read(art):
        p = os.path.join(ROOT, art.split(":", 1)[1])
        return open(p, encoding="utf-8").read() if os.path.exists(p) else None
    read_final = read_final or _read
    by = {}
    for e in events:
        by.setdefault(e["artifact"], []).append(e)
    chs = {a: chapter_metrics(a, by.get(a, []), read_final(a), text_for) for a in arts}
    total_w = sum(c["final_words"] or 0 for c in chs.values() if c["words"])
    book_words = None if not total_w else {
        k: round(sum(c["words"][k] * c["final_words"] for c in chs.values() if c["words"]) / total_w, 4)
        for k in WORD_CLASSES}
    # One decision per pull request action, not one per file it touched.
    seen, uniq = set(), []
    for e in events:
        if e["event"] == "decide":
            key = (e.get("pr") or e["id"], e["kind"], e["at"], e["actor"])
            if key not in seen:
                seen.add(key)
                uniq.append(e)
    return {
        "metric": METRIC,
        "events": len(events),
        "book": {"decided": decided(uniq), "decisions": len(uniq),
                 "decisions_relayed": sum(1 for e in uniq if e.get("relayed_by")),
                 "words": book_words,
                 "words_measured_chapters": sum(1 for c in chs.values() if c["words"]),
                 "value_source": None if not any(c["value_source"] for c in chs.values()) else
                 {k: sum((c["value_source"] or {}).get(k, 0) for c in chs.values()) for k in claims_mod.CLASSES}},
        "chapters": chs,
        "known_gaps": [
            "choices a model makes while drafting are not recorded as decisions, so `decided` counts only "
            "recorded decisions and reads high",
            "human-expressed credits only text the author committed or sent; answers and dictation that shaped a "
            "draft are not credited yet",
        ],
        "not_recomputable_here": [
            "words credited from the author's private notes and messages (sources.private): the private ledger "
            "counts them; this report leaves them out, so `expressed` here can only be lower",
            "decisions the private ledger derives from the text of the author's notes (its metric_version 3+)",
        ],
        "about": "Null means not measurable, never zero. `words` sums to 1; never quote `expressed` alone.",
    }


# ------------------------------------------------------------------ cli

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--log", default=LOG)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("pull")
    s.add_argument("--emitter-dir", required=True)
    s.add_argument("--branch", default="main")
    s = sub.add_parser("import")
    s.add_argument("events")
    s = sub.add_parser("verify")
    s.add_argument("--base", help="git ref whose log must be a prefix of this one")
    sub.add_parser("gate")
    s = sub.add_parser("report")
    s.add_argument("--out", default="-")
    a = ap.parse_args(argv)

    if a.cmd == "pull":
        print(f"added {pull(a.emitter_dir, a.branch, a.log)} events")
        return 0
    if a.cmd == "import":
        added = import_events(a.events, a.log)
        print(f"added {added} events")
        return 0
    lines = read_lines(a.log)
    if a.cmd == "verify":
        base = None
        if a.base:
            rel = os.path.relpath(a.log, ROOT)
            shown = git("show", f"{a.base}:{rel}")
            base = [] if shown is None else [ln for ln in shown.splitlines() if ln.strip()]
        errs = verify(lines, base)
        for e in errs:
            print(f"::error::{e}")
        print(f"{len(lines)} events, chain {'broken' if errs else 'ok'}")
        return 1 if errs else 0
    events = [json.loads(ln) for ln in lines]
    if a.cmd == "gate":
        empty = without_events(events, chapters())
        for c in empty:
            print(f"::error::{c.split(':', 1)[1]} has no authorship events")
        print(f"{len(chapters()) - len(empty)} of {len(chapters())} chapters have events")
        return 1 if empty else 0
    rep = report(events, chapters())
    text = json.dumps(rep, indent=1, sort_keys=True) + "\n"
    if a.out == "-":
        sys.stdout.write(text)
    else:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
