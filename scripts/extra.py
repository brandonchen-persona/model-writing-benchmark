#!/usr/bin/env python3
"""The two highest screen setups, which the selection rule left out of the finals.

Added after the results were seen, so it is reported apart and changes nothing in results/full/.
Same finals prompts, same judges, same strictness correction, plus head-to-head pairs with the two
leading finalists.

Usage: python3 scripts/extra.py run|report|dry
Outputs go to results/extra/.
"""
import collections
import json
import pathlib
import statistics
import sys
import tempfile

import checks
import full
import pilot
import run
from sensitivity import SHARED_PANEL, decided, jsonl, scored

EXTRA = [("claude-sonnet-5-6", "high"), ("claude-opus-5-6", "high")]
LEADERS = [("gpt-6.3-astra", "low"), ("gpt-6.2-sol", "low")]
# What the main run had spent, and the most the owner approved on top of it.
MAIN_SPENT, APPROVED = 375.34, 55.0
OUT = run.ROOT / "results/extra"


def passing():
    return [j for j in full.MODELS if decided("judge-check")[j]["passed"]]


def pipeline(runner):
    checks.self_test()
    pieces = runner.write("extra-pieces", full.piece_jobs(EXTRA, "finals"))
    runner.score("extra-scores", pieces, passing(), "extra")
    both = jsonl("finals-pieces") | pieces
    jobs = [job for one in EXTRA for leader in LEADERS for job in full.pair_jobs(both, [one, leader], passing())]
    runner.judge("extra-pairs", jobs, lambda r: full.pair_verdict(r) is not None)


def report(runner):
    pieces = jsonl("finals-pieces") | runner.load("extra-pieces")
    records = jsonl("finals-scores") | runner.load("extra-scores")
    assigned = decided("judges-finals") | json.loads((runner.out / "judges-extra.json").read_text())
    strictness = {j: t["strictness"] for j, t in decided("judge-check").items()}
    rows = full.rows(pieces, records, assigned, strictness)
    groups = full.by_setup(rows)
    found = {c: full.summary(g) for c, g in groups.items()}
    ranked = sorted(found, key=lambda c: -found[c]["overall"])

    def label(setup):
        return full.name_of(setup) + (" (extra)" if setup in EXTRA else "")

    def gap(a, b):
        mean, low, high = full.difference(groups[a], groups[b])
        return f"{mean:+.1f} ({low:+.1f} to {high:+.1f})"

    out = ["# Extra: the two highest screen setups", "",
           "Added after the results were seen, at the owner's request. It changes nothing in "
           "[the main report](../full/report.md). Same 144 finals prompts, same judges, same strictness correction. "
           "Gaps are in points out of 100 on the same prompts, with a 95% interval.", "",
           "| Setup | Overall | Quality | Rules passed | Ahead of Astra low | Ahead of Sol low | Cost a piece | Usable |",
           "|---|---|---|---|---|---|---|---|"]
    for c in ranked:
        s = found[c]
        out.append(f"| {label(c)} | {s['overall']:.1f} | {s['q']:.2f} | {s['r']:.0%} | {gap(c, LEADERS[0])} | "
                   f"{gap(c, LEADERS[1])} | {full.usd(s['cost'])} | {s['usable']:.0%} |")
    best = found[ranked[0]]
    good = [c for c in ranked if full.as_good(found[c], best)]
    out += ["", "## If these two had been finalists", "",
            f"- Highest score: {full.name_of(ranked[0])}.",
            f"- As good as it: {', '.join(full.name_of(c) for c in good)}.",
            f"- Cheapest that is as good: {full.name_of(min(good, key=lambda c: found[c]['cost']))}."]

    ways = {"As run": {}, "No strictness shift": {"strictness": {}},
            "Only Google, DeepSeek and Qwen judges": {"companies": SHARED_PANEL}}
    values = {}
    for name, change in ways.items():
        q = scored(pieces, records, assigned, change.get("strictness", strictness), companies=change.get("companies"))
        values[name] = {c: full.summary(g) for c, g in
                        full.by_setup({k: {**rows[k], "q": q[k]} for k in rows if k in q}).items()}
    out += ["", "## With one scoring choice changed", "",
            "| Setup | " + " | ".join(ways) + " |", "|---" * (len(ways) + 1) + "|"]
    shown = [c for c in ranked if c in EXTRA or c in ranked[:5]]
    out += [f"| {label(c)} | " + " | ".join(f"{values[w][c]['overall']:.1f}" for w in ways) + " |" for c in shown]

    tallies = collections.defaultdict(collections.Counter)
    # Only prompts judged in both orders count, so which piece came first cannot tilt a tally.
    pairs = runner.load("extra-pairs")
    both_orders = {k: v for k, v in pairs.items() if k[:-1] + str(1 - int(k[-1])) in pairs}
    for record in both_orders.values():
        answer = full.pair_verdict(record)
        if not answer:
            continue
        sides = [(pieces[record[k]]["writer"], pieces[record[k]]["writer_level"]) for k in ("first", "second")]
        tally = tallies[tuple(sorted(sides, key=lambda c: c not in EXTRA))]
        tally["same" if answer == "same" else sides[answer == "B"]] += 1
        tally["first"] += answer == "A"
    out += ["", "## Head to head", "", "Each prompt judged in both orders by a judge from neither company.", ""]
    for (one, leader), tally in sorted(tallies.items()):
        total = tally[one] + tally[leader] + tally["same"]
        out.append(f"- {label(one)} won {tally[one]}, {label(leader)} won {tally[leader]}, same {tally['same']}. "
                   f"The piece shown first won {tally['first'] / total:.0%}.")

    extra_pieces = runner.load("extra-pieces")
    everything = []
    for stage in ("extra-pieces", "extra-scores", "extra-pairs"):
        kept = runner.load(stage)
        everything += kept.values()
        (runner.out / f"{stage}.jsonl").write_text("".join(json.dumps({"key": k, **v}) + "\n" for k, v in kept.items()))
    wrong = sum(not run.same_model(runner.local["model_ids"][r["model"]], r["answered_as"]) for r in everything)
    cut = sum(r["finish_reason"] != "stop" for r in everything)
    words = {c: statistics.fmean(checks.format_checks(p["text"], p["length"])["words"] for p in extra_pieces.values()
                                 if (p["writer"], p["writer_level"]) == c) for c in EXTRA}
    out += ["", "## The run", "",
            "- Word count right: " + ", ".join(f"{full.name_of(c)} {v:.0%}" for c, v in words.items()) + ".",
            f"- Head to head: {len(pairs):,} of 1,152 comparisons ran before the ${APPROVED:.0f} limit; "
            f"the tallies use the {len(both_orders):,} where both orders ran.",
            f"- {len(everything):,} answers kept. Answered by a different model than asked: {wrong}. Stopped before finishing: {cut}.",
            f"- This extra cost ${runner.total - MAIN_SPENT:.2f}. Spent in all: ${runner.total:.2f} of $500."]
    (runner.out / "report.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


def dry(local):
    calls, out = [], pathlib.Path(tempfile.mkdtemp(prefix="windshell-extra-dry-"))
    fake = full.made_up(local, calls)

    def request(loc, model, prompt, level, system=None):
        # The pairs include real finalist pieces, which the stand-in judge cannot grade.
        if not prompt.startswith("Two pieces"):
            return fake(loc, model, prompt, level, system)
        calls.append(model["id"])
        usage = {"prompt_tokens": len(prompt) // 4, "completion_tokens": 400}
        return json.dumps({"better": "A", "reason": ""}), usage, "stop", local["model_ids"][model["id"]]

    run.request = request
    run.LEDGER = out / "spend.jsonl"
    run.LEDGER.write_text(json.dumps({"stage": "carried", "key": "", "cost_usd": MAIN_SPENT}) + "\n")
    run.spent = lambda: MAIN_SPENT
    runner = full.Runner(local, out)
    pipeline(runner)
    report(runner)
    first = len(calls)
    pipeline(runner)
    assert len(calls) == first, f"a restart made {len(calls) - first} calls again"
    assert runner.total <= full.CAP_USD
    print(f"dry: ok. {first:,} calls, ${runner.total - MAIN_SPENT:.0f} at the pilot's token counts, limit ${APPROVED:.0f}.")


def main():
    local = json.loads(run.read("scripts/local.json"))
    full.CAP_USD = MAIN_SPENT + APPROVED
    if sys.argv[1:] == ["dry"]:
        return dry(local)
    runner = full.Runner(local, OUT)
    if sys.argv[1:] == ["report"]:
        return report(runner)
    if sys.argv[1:] != ["run"]:
        raise SystemExit(__doc__)
    try:
        pipeline(runner)
        report(runner)
    except Exception as error:
        runner.log(f"STOPPED: {error!r}, ${runner.total:.2f} spent")
        raise
    runner.log(f"DONE: ${runner.total:.2f} spent in all")


if __name__ == "__main__":
    main()
