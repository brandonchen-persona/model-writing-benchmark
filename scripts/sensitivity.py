#!/usr/bin/env python3
"""Checks how far the finals ranking depends on choices made in scoring. Makes no calls.

Usage: python3 scripts/sensitivity.py
Writes results/full/sensitivity.md.
"""
import collections
import json
import statistics

import checks
import full
import pilot
import run

OUT = run.ROOT / "results/full"
# Judges that could score both Anthropic's and OpenAI's pieces.
SHARED_PANEL = ("Google", "DeepSeek", "Qwen")


def jsonl(stage):
    return {r.pop("key"): r for r in map(json.loads, (OUT / f"{stage}.jsonl").read_text().splitlines())}


def decided(name):
    return json.loads((OUT / f"{name}.json").read_text())


def scored(pieces, records, assigned, strictness, clip=True, companies=None):
    """Judged quality for each piece, one of several ways."""
    out = {}
    for key, piece in pieces.items():
        found = []
        for judge in assigned.get(key, []):
            record = records.get(f"{key}@{judge}")
            answer = pilot.parse(record, piece) if record else None
            if answer and (companies is None or full.COMPANY[judge] in companies):
                value = pilot.quality(answer, piece) - strictness.get(judge, 0)
                found.append(min(5, max(1, value)) if clip else value)
        if found:
            out[key] = statistics.fmean(found[:3])
    return out


def main():
    table = decided("judge-check")
    strictness = {j: t["strictness"] for j, t in table.items()}
    pieces, records, assigned = jsonl("finals-pieces"), jsonl("finals-scores"), decided("judges-finals")
    more = run.ROOT / "results/extra"
    extra_pieces = full.read_jsonl(more / "extra-pieces.jsonl")
    if extra_pieces:
        pieces |= extra_pieces
        records |= full.read_jsonl(more / "extra-scores.jsonl")
        assigned |= json.loads((more / "judges-extra.json").read_text())
    extras = {(p["writer"], p["writer_level"]) for p in extra_pieces.values()}

    def shown(setup):
        return full.name_of(setup) + (" (extra)" if setup in extras else "")

    base = full.rows(pieces, records, assigned, strictness)
    ways = {
        "As run": {},
        "No cap at 5 after the strictness shift": {"clip": False},
        "No strictness shift": {"strictness": {}},
        "Only Google, DeepSeek and Qwen judges": {"companies": SHARED_PANEL},
    }
    setups = list(full.by_setup(base))
    out = ["# How firm is the finals ranking", "",
           "Overall score of each finalist when one scoring choice is changed, with the two extra setups that "
           "were run after the results. Made by `scripts/sensitivity.py` from the saved answers.", ""]
    values = {}
    for label, change in ways.items():
        q = scored(pieces, records, assigned, change.get("strictness", strictness),
                   change.get("clip", True), change.get("companies"))
        rows = {k: {**base[k], "q": q[k]} for k in base if k in q}
        values[label] = {c: full.summary(g) for c, g in full.by_setup(rows).items()}
    ranked = sorted(setups, key=lambda c: -values["As run"][c]["overall"])
    out += ["| Setup | " + " | ".join(ways) + " | Quality only, as run |", "|---" * (len(ways) + 2) + "|"]
    for c in ranked:
        out.append(f"| {shown(c)} | " + " | ".join(f"{values[w][c]['overall']:.1f}" for w in ways)
                   + f" | {values['As run'][c]['q']:.2f} |")

    out += ["", "## What holds back each finalist", "",
            "Share of finals pieces. A piece is usable when it keeps every format line and every rule code can "
            "read, and scores at least 4.", "",
            "| Setup | Usable | Word count right | Shape right | Code-read rules all kept | Scored 4 or more |",
            "|---|---|---|---|---|---|"]
    groups = full.by_setup(base)
    for c in ranked:
        mine = list(groups[c].values())
        hard = [all(ok for r, ok in row["rules"].items() if r in checks.HARD) or row["style"] == "h0" for row in mine]
        share = lambda xs: f"{statistics.fmean(xs):.0%}"
        out.append(f"| {shown(c)} | {share([r['usable'] for r in mine])} | "
                   f"{share([r['rules']['format words'] for r in mine])} | "
                   f"{share([r['rules']['format shape'] for r in mine])} | {share(hard)} | "
                   f"{share([r['q'] >= 4 for r in mine])} |")

    screen = full.rows(jsonl("screen-pieces"), jsonl("screen-scores"), decided("judges-screen"), strictness)
    groups = full.by_setup(screen)
    out += ["", "## Screen leaders that did not reach the finals", "",
            "Each model entered the finals at one level, the cheapest within the margins of its best. That left "
            "out the two highest screen scores, which the extra then ran on the finals prompts (tables above). "
            "Gaps here are on the same 48 screen prompts.", ""]
    for left_out in (("claude-sonnet-5-6", "high"), ("claude-opus-5-6", "high")):
        for finalist in (("gpt-6.3-astra", "low"), ("gpt-6.2-sol", "low")):
            gap, low, high = full.difference(groups[left_out], groups[finalist])
            out.append(f"- {full.name_of(left_out)} minus {full.name_of(finalist)}: "
                       f"{gap:+.1f} points (95% {low:+.1f} to {high:+.1f}).")

    wins = collections.Counter()
    for record in jsonl("pairs").values():
        answer = full.pair_verdict(record)
        if not answer or answer == "same":
            continue
        a, b = (pieces[record[k]] for k in ("first", "second"))
        if "claude-sonnet-5-6" in (a["writer"], b["writer"]):
            wins[record["judge"], (a if answer == "A" else b)["writer"] == "claude-sonnet-5-6"] += 1
    out += ["", "## Who preferred Claude Sonnet in pairs", "",
            "Share of each judge's comparisons that Sonnet 5.6 medium won against the two OpenAI finalists.", ""]
    for judge in full.MODELS:
        total = wins[judge, True] + wins[judge, False]
        if total:
            out.append(f"- {judge}: {wins[judge, True] / total:.0%} of {total}.")
    (OUT / "sensitivity.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
