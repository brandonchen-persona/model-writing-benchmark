#!/usr/bin/env python3
"""The pilot: writes a small set of pieces, checks and judges them, and reports what the full run needs to know.

Usage: python3 scripts/pilot.py [report]
With no argument it makes the calls still missing, then reports. `report` makes no calls.
Outputs go to results/pilot/.
"""
import concurrent.futures as cf
import json
import pathlib
import random
import re
import statistics
import sys

import checks
import run

OUT = run.ROOT / "results/pilot"
READERS = ["urban-running", "trail-running", "bike-commute", "ultralight-hiking"]
# style, brief, length, tone. None of these is a screen or finals cell.
CELLS = [("h0", "b2", "short", "funny"), ("h2", "b1", "medium", "somber"), ("h3", "b3", "long", "thoughtful")]
SHARED_PER_CELL = 4
REPEATS = 3
JUDGE_LEVEL = "low"
# name: affected criterion, paragraph the sentence goes into, sentence. "shuffled" reverses the paragraphs.
FAULTS = {
    "false-claim": ("C6", 1, "It is also completely waterproof, even in hours of heavy rain."),
    "jargon": ("C3", 0, "Dial in your CFM and MVTR, and pair it with bibs, a merino base and a fresh DWR treatment."),
    "shuffled": ("C7", None, None),
}


def known_cells():
    text = run.read("config/screen-cells.yaml") + run.read("config/finals-cells.yaml")
    return set(re.findall(r"style: (\w+), brief: (\w+), length: (\w+), tone: (\w+)", text))


def piece_jobs():
    assert not set(CELLS) & known_cells(), "a pilot cell is also a screen or finals cell"
    configs = [(model, level) for model in run.models() for level in model["levels"]]
    for i, (model, level) in enumerate(configs):
        for c, (style, brief, length, tone) in enumerate(CELLS):
            reader = READERS[(i + c) % len(READERS)]
            parts = (f"briefs/{reader}/{brief}.md", f"prompts/length-{length}.md", f"prompts/tone-{tone}.md")
            yield {
                "key": f"{model['id']}__{level}__{c + 1}",
                "model": model,
                "level": level,
                "system": None if style == "h0" else run.read(f"harnesses/{style}.md"),
                "prompt": "\n\n".join(run.read(p).strip() for p in parts),
                "extra": {"writer": model["id"], "writer_level": level, "reader": reader,
                          "style": style, "brief": brief, "length": length, "tone": tone},
            }


def call_all(local, stage, jobs):
    with cf.ThreadPoolExecutor(local["concurrency"]) as pool:
        running = {
            pool.submit(run.ask, local, stage, j["key"], j["model"], j["prompt"], j["level"],
                        j["extra"], j.get("system"), OUT): j["key"]
            for j in jobs
        }
        for done in cf.as_completed(running):
            try:
                result = done.result()
            except Exception as error:
                result = f"failed: {error!r}"
            if result != "kept":
                print(stage, running[done], result, flush=True)


def load(stage):
    return {p.stem: json.loads(p.read_text()) for p in sorted((OUT / stage).glob("*.json"))}


def weights():
    return {c: float(w) for c, w in re.findall(r"^## (C\d+)\. .+? \(weight ([\d.]+)\)$", run.read("rubric/agreed.md"), re.M)}


def criteria_text():
    text = run.read("rubric/agreed.md")
    return text[text.index("Do not lower"):text.index("## Final score")].strip()


def paragraph_plan(length):
    lines = [line[2:] for line in run.read(f"prompts/length-{length}.md").splitlines() if line.startswith("- paragraph")]
    return [line[0].upper() + line[1:] + "." for line in lines]


def judged_checks(piece):
    found = [{"id": f"P{n}", "rule": line} for n, line in enumerate(paragraph_plan(piece["length"]), 1)]
    # An H0 piece was given no rules; the full run still checks the shared ones on it, as the baseline.
    style = "h1" if piece["style"] == "h0" and piece.get("baseline") else piece["style"]
    if style != "h0":
        numbered = dict(re.findall(r"^(\d+)\. (.+)$", run.read(f"harnesses/{style}.md"), re.M))
        numbers = run.rule_numbers(style)
        found += [{"id": rule, "rule": numbered[str(numbers[rule])]} for rule in checks.RULES_IN[style] if rule not in checks.HARD]
    return found


def reader_text(reader):
    text = run.read("judge/intent.md")
    intro = text[text.index("\n"):text.index("\n## ")].strip()
    section = re.search(rf"^## {reader.replace('-', ' ').capitalize()}\n(.*?)(?=^## |\Z)", text, re.M | re.S).group(1)
    return f"{intro}\n\n{section.strip()}"


def judge_prompt(piece, text):
    noticed = checks.flags(text)
    listed = []
    for check in judged_checks(piece):
        hint = f" Code noticed: {' / '.join(json.dumps(q) for q in noticed[check['id']])}" if check["id"] in noticed else ""
        listed.append(f"- {check['id']}: {check['rule']}{hint}")
    facts = run.read("judge/facts.md")
    sections = [
        ("BRIEF", run.read(f"briefs/{piece['reader']}/{piece['brief']}.md")),
        ("PARAGRAPH PLAN", "\n".join(paragraph_plan(piece["length"]))),
        ("FACT SHEET", facts[facts.index("\n"):]),
        ("READER", reader_text(piece["reader"])),
        ("SCORING CRITERIA", criteria_text()),
        ("CHECKS", "\n".join(listed)),
        ("PIECE", text),
    ]
    return run.read("judge/score.md") + "".join(f"\n=== {name} ===\n{body.strip()}\n" for name, body in sections)


def parse(record, piece):
    """The judge's answer, or None if it did not answer everything."""
    try:
        answer = run.answer_json(record)
        scores = {s["id"]: float(s["score"]) for s in answer["scores"]}
        broken = {c["id"]: bool(c["broken"]) for c in answer["checks"]}
        tone = (str(answer["tone"]["name"]).strip().lower(), float(answer["tone"]["score"]))
    except (ValueError, KeyError, TypeError):
        return None
    wanted = set(weights()) - {"C5"}
    if not wanted <= set(scores) or not {c["id"] for c in judged_checks(piece)} <= set(broken):
        return None
    if not all(1 <= v <= 5 for v in [*scores.values(), tone[1]]):
        return None
    return {"scores": scores, "broken": broken, "tone": tone}


def quality(answer, piece):
    scores = dict(answer["scores"])
    name, rating = answer["tone"]
    scores["C5"] = rating if name == piece["tone"] else 1
    w = weights()
    return sum(w[c] * scores[c] for c in w) / sum(w.values())


def plan():
    """Which judges score which pieces. Fixed by the planned pieces, so a rerun assigns the same ones."""
    jobs = {j["key"]: j for j in piece_jobs()}
    judges = run.models()
    company = {m["id"]: m["company"] for m in judges}
    rng = random.Random(3)
    order = sorted(jobs)
    rng.shuffle(order)
    used = {m["id"]: 0 for m in judges}
    assigned = {}
    for key in order:
        chosen = []
        for _ in range(3):
            taken = {company[jobs[key]["extra"]["writer"]]} | {m["company"] for m in chosen}
            pick = min((m for m in judges if m["company"] not in taken), key=lambda m: (used[m["id"]], rng.random()))
            chosen.append(pick)
            used[pick["id"]] += 1
        assigned[key] = chosen
    shared = []
    for c in range(len(CELLS)):
        shared += rng.sample(sorted(k for k in jobs if k.endswith(f"__{c + 1}")), SHARED_PER_CELL)
    faults, free = {}, list(shared)
    for fault in ("jargon", "false-claim", "shuffled"):
        fit = [k for k in free if fault != "jargon" or jobs[k]["extra"]["reader"] in ("urban-running", "bike-commute")]
        for key in rng.sample(fit, min(2, len(fit))):
            faults[key] = fault
            free.remove(key)
    return jobs, assigned, shared, faults, rng.sample(shared, REPEATS)


def damage(text, fault):
    parts = checks.paragraphs(text)
    _, where, sentence = FAULTS[fault]
    if where is None:
        parts = parts[::-1]
    else:
        parts[min(where, len(parts) - 1)] += " " + sentence
    return "\n\n".join(parts)


def judge_jobs(pieces):
    _, assigned, shared, faults, repeats = plan()
    judges = run.models()
    wanted = [(key, judge, "") for key in assigned for judge in assigned[key]]
    wanted += [(key, judge, "") for key in shared for judge in judges if judge not in assigned[key]]
    wanted += [(key, judge, faults[key]) for key in faults for judge in judges]
    wanted += [(key, judge, "again") for key in repeats for judge in judges]
    for key, judge, variant in wanted:
        piece = pieces.get(key)
        if piece is None:
            continue
        text = damage(piece["text"], variant) if variant in FAULTS else piece["text"]
        yield {
            "key": "@".join(filter(None, [key, judge["id"], variant])),
            "model": judge,
            "level": JUDGE_LEVEL,
            "prompt": judge_prompt(piece, text),
            "extra": {"piece": key, "judge": judge["id"], "variant": variant},
        }


def ranks(values):
    ordered = sorted(values)
    return [ordered.index(v) + (ordered.count(v) - 1) / 2 for v in values]


def mean(values):
    values = [v for v in values if v is not None]
    return sum(values) / len(values) if values else None


def show(value, digits=2):
    return "n/a" if value is None else f"{value:.{digits}f}"


def report(local):
    jobs, assigned, shared, faults, repeats = plan()
    pieces, records = load("pieces"), load("scores")
    judges = run.models()
    company = {m["id"]: m["company"] for m in judges}
    answers, unreadable = {}, []
    for name, record in records.items():
        answers[name] = parse(record, pieces[record["piece"]])
        if answers[name] is None:
            unreadable.append(name)

    def q(key, judge, variant=""):
        answer = answers.get("@".join(filter(None, [key, judge, variant])))
        return None if answer is None else quality(answer, pieces[key])

    results = {}
    for key, piece in pieces.items():
        fmt = checks.format_checks(piece["text"], piece["length"])
        hard = {r: ok for r, ok in checks.hard_rules(piece["text"]).items() if r in checks.RULES_IN[piece["style"]]}
        opinions = [a for a in (answers.get(f"{key}@{m['id']}") for m in assigned[key]) if a]
        judged = {c["id"]: sum(a["broken"][c["id"]] for a in opinions) < 2 for c in judged_checks(piece)} if len(opinions) >= 2 else {}
        passed = [*fmt.values(), *hard.values(), *judged.values()]
        results[key] = {"format": fmt, "hard": hard, "R": sum(passed) / len(passed),
                        "Q": mean([q(key, m["id"]) for m in assigned[key]])}

    everything = [*pieces.values(), *records.values()]
    total = run.spent()
    ledger = [json.loads(line) for line in run.LEDGER.read_text().splitlines()]
    pilot_cost = sum(e["cost_usd"] for e in ledger if e["stage"] in ("pieces", "scores"))
    wrong = [r for r in everything if not run.same_model(local["model_ids"][r["model"]], r["answered_as"])]
    cut = [r for r in everything if r["finish_reason"] != "stop"]
    out = ["# Pilot report", "",
           f"- Pieces: {len(pieces)} of {len(jobs)}. Judge answers: {len(records)}, {len(unreadable)} unreadable.",
           f"- Spent on the pilot: ${pilot_cost:.2f}. Spent in all, with the reviews: ${total:.2f}.",
           "", "## Gateway", "",
           f"- Answered by a different model than asked: {len(wrong)} of {len(everything)} calls.",
           f"- Stopped before finishing: {len(cut)} calls" + (f" ({', '.join(sorted({r['model'] for r in cut}))})." if cut else "."),
           f"- Calls without a token count: {sum(r['output_tokens'] is None for r in everything)}."]
    sizes = {}
    for key, piece in pieces.items():
        job = jobs[key]
        chars = len(job["prompt"]) + len(job["system"] or "")
        sizes.setdefault(piece["model"], []).append(1000 * (piece["input_tokens"] or 0) / chars)
    per_model = {m: mean(v) for m, v in sizes.items()}
    middle = statistics.median(per_model.values())
    odd = [f"{m} ({v:.0f})" for m, v in per_model.items() if not 0.6 * middle <= v <= 1.5 * middle]
    out.append(f"- Input tokens per 1,000 characters sent: {min(per_model.values()):.0f} to {max(per_model.values()):.0f}, "
               f"middle {middle:.0f}. Far from the middle: {', '.join(odd) or 'none'}.")

    out += ["", "## Reasoning levels", "", "Mean reasoning tokens per piece, lowest level first.", ""]
    for model in judges:
        by_level = [(lv, mean([p["reasoning_tokens"] for p in pieces.values()
                              if p["model"] == model["id"] and p["writer_level"] == lv])) for lv in model["levels"]]
        values = [v for _, v in by_level]
        verdict = "not reported" if None in values else ("rises with level" if values == sorted(set(values)) else "does not rise steadily")
        out.append(f"- {model['id']}: " + ", ".join(f"{lv} {show(v, 0)}" for lv, v in by_level) + f". {verdict}.")

    out += ["", "## Format and rules", ""]
    for length in ("short", "medium", "long"):
        rows = [r["format"] for k, r in results.items() if pieces[k]["length"] == length]
        if rows:
            out.append(f"- {length}: " + ", ".join(f"{name} right in {sum(r[name] for r in rows)} of {len(rows)}" for name in rows[0]) + ".")
    broken = {}
    for r in results.values():
        for rule, ok in r["hard"].items():
            broken.setdefault(rule, []).append(ok)
    out.append("- Rules read by code, share followed: " + ", ".join(f"{rule} {mean(v):.0%}" for rule, v in sorted(broken.items())) + ".")

    qs = [r["Q"] for r in results.values() if r["Q"] is not None]
    by_config = {}
    for key, r in results.items():
        by_config.setdefault(key.rsplit("__", 1)[0], []).append(r["Q"])
    config_means = [mean(v) for v in by_config.values() if mean(v) is not None]
    out += ["", "## Scores", "",
            f"- Quality: mean {mean(qs):.2f} on 1 to 5, spread (standard deviation) {statistics.pstdev(qs):.2f}.",
            f"- Setup averages run from {min(config_means):.2f} to {max(config_means):.2f} over 3 pieces each. Too few to rank.",
            f"- Rules passed: mean {mean([r['R'] for r in results.values()]):.0%}.", "", "## Tone", ""]
    for tone in ("funny", "somber", "thoughtful"):
        heard = [a["tone"][0] for k, p in pieces.items() if p["tone"] == tone
                 for a in (answers.get(f"{k}@{m['id']}") for m in assigned[k]) if a]
        if heard:
            others = {n: heard.count(n) for n in set(heard) if n != tone}
            out.append(f"- {tone} asked: judges heard it {heard.count(tone)} of {len(heard)} times."
                       + (f" Otherwise {', '.join(f'{n} {c}' for n, c in others.items())}." if others else ""))

    out += ["", "## Judges", "",
            "Strictness is the gap from the other judges. Agreement is the rank correlation with them (pass at 0.4). "
            "Faults caught is how often a damaged copy scored lower on the affected criterion (pass at 80%). "
            "Repeat gap is the change in quality on a second scoring.", "",
            "| Judge | Strictness | Agreement | Faults caught | Repeat gap |", "|---|---|---|---|---|"]
    for judge in judges:
        mine, others, gaps = [], [], []
        for key in shared:
            own = q(key, judge["id"]) if key in pieces else None
            rest = mean([q(key, m["id"]) for m in judges if m["id"] != judge["id"]]) if key in pieces else None
            if own is None or rest is None:
                continue
            mine.append(own)
            others.append(rest)
            if company[pieces[key]["writer"]] != judge["company"]:
                gaps.append(own - rest)
        try:
            agreement = statistics.correlation(ranks(mine), ranks(others))
        except statistics.StatisticsError:
            agreement = None
        caught = []
        for key, fault in faults.items():
            before = answers.get(f"{key}@{judge['id']}")
            after = answers.get(f"{key}@{judge['id']}@{fault}")
            if before and after:
                criterion = FAULTS[fault][0]
                caught.append(after["scores"][criterion] < before["scores"][criterion])
        again = [abs(q(k, judge["id"]) - q(k, judge["id"], "again")) for k in repeats
                 if k in pieces and q(k, judge["id"]) is not None and q(k, judge["id"], "again") is not None]
        out.append(f"| {judge['id']} | {show(mean(gaps))} | {show(agreement)} | {sum(caught)} of {len(caught)} | {show(mean(again))} |")
    for fault in FAULTS:
        hits = []
        for name, record in records.items():
            if record["variant"] != fault or not answers[name]:
                continue
            before = answers.get(f"{record['piece']}@{record['judge']}")
            if before:
                hits.append(answers[name]["scores"][FAULTS[fault][0]] < before["scores"][FAULTS[fault][0]])
        out.append(("\n" if fault == next(iter(FAULTS)) else "") + f"- {fault}: caught {sum(hits)} of {len(hits)} times.")

    piece_cost = {}
    for p in pieces.values():
        piece_cost.setdefault((p["model"], p["writer_level"]), []).append(p["cost_usd"])
    writing = sum(96 * mean(v) for v in piece_cost.values()) + 1152 * mean([p["cost_usd"] for p in pieces.values()])
    per_score = mean([r["cost_usd"] for r in records.values()])
    calls = {"pieces": 3648 + 1152, "scores": 3 * 4800 + 13 * 150 + 13 * 20 + 13 * 30, "pairs": 900}
    judging = per_score * (calls["scores"] + calls["pairs"])
    seconds = calls["pieces"] * mean([p["seconds"] for p in pieces.values()]) + (calls["scores"] + calls["pairs"]) * mean([r["seconds"] for r in records.values()])
    out += ["", "## Cost and time for the full run", "",
            f"- A piece costs ${mean([p['cost_usd'] for p in pieces.values()]):.4f} and takes {mean([p['seconds'] for p in pieces.values()]):.0f}s on average.",
            f"- A judge answer costs ${per_score:.4f} and takes {mean([r['seconds'] for r in records.values()]):.0f}s on average.",
            f"- Screen and finals: writing about ${writing:.0f}, judging and pairs about ${judging:.0f}, "
            f"total with what is spent about ${writing + judging + total:.0f}. The cap is $500. This counts every judge equally and so runs low: see scripts/estimate.py.",
            f"- {sum(calls.values()):,} calls. About {seconds / 3600 / 5:.0f} hours at 5 at a time, {seconds / 3600 / 10:.0f} hours at 10."]
    (OUT / "report.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


def main():
    local = json.loads(run.read("scripts/local.json"))
    if sys.argv[1:] != ["report"]:
        checks.self_test()
        call_all(local, "pieces", list(piece_jobs()))
        pieces = load("pieces")
        jobs = list(judge_jobs(pieces))
        call_all(local, "scores", jobs)
        bad = [j for j in jobs if (OUT / f"scores/{j['key']}.json").exists()
               and parse(json.loads((OUT / f"scores/{j['key']}.json").read_text()), pieces[j["extra"]["piece"]]) is None]
        for job in bad:
            (OUT / f"scores/{job['key']}.json").unlink()
        if bad:
            print(f"asking again for {len(bad)} unreadable judge answers", flush=True)
            call_all(local, "scores", bad)
    report(local)


if __name__ == "__main__":
    main()
