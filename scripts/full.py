#!/usr/bin/env python3
"""The screen and the finals. Runs unattended and picks up where it stopped.

Usage: python3 scripts/full.py run|report|dry
`run` makes the calls still missing, then reports. `report` makes no calls. `dry` runs the whole
pipeline on made-up answers in a temporary folder, to test it without spending anything.
Outputs go to results/full/.
"""
import collections
import concurrent.futures as cf
import hashlib
import itertools
import json
import pathlib
import random
import re
import statistics
import sys
import tempfile
import threading
import time

import checks
import estimate
import pilot
import run

CAP_USD = 500.0
MARGIN_Q, MARGIN_R = 0.21, 0.053
SHARED, FAULTY, REPEATS, EXTRA_HIGH, JUDGES_PER_PIECE = 150, 30, 20, 3, 3
JUDGE_LEVEL = "low"
# Gemini 3.8 Flash doubles in price on 1 January 2027, and value rankings use that price.
LATER_PRICE = {"gemini-3.8-flash": 2.0}
MODELS = {m["id"]: m for m in run.models()}
COMPANY = {name: m["company"] for name, m in MODELS.items()}
TAGS = ("writer", "writer_level", "reader", "style", "brief", "length", "tone", "prompt_id")


def measured():
    writing, judging = collections.defaultdict(list), collections.defaultdict(list)
    for p in pilot.load("pieces").values():
        writing[p["model"], p["writer_level"]].append(p["cost_usd"])
    for r in pilot.load("scores").values():
        judging[r["judge"]].append(r["cost_usd"])
    return writing, judging


WRITING, JUDGING = measured()
JUDGE_COST = statistics.fmean(statistics.fmean(v) for v in JUDGING.values())


def write_cost(model, level):
    """Expected cost of one piece. The pilot did not run extra high, taken as four times high."""
    if (model, level) in WRITING:
        return statistics.fmean(WRITING[model, level])
    return 4 * statistics.fmean(WRITING[model, "high"])


def write_reserve(model, level):
    if (model, level) in WRITING:
        return 2 * max(WRITING[model, level])
    return 8 * max(WRITING[model, "high"])


def screen_cost():
    configs = [(name, level) for name, m in MODELS.items() for level in m["levels"]]
    answers = (48 * len(configs) - SHARED) * JUDGES_PER_PIECE + len(MODELS) * (SHARED + FAULTY + REPEATS)
    return sum(48 * write_cost(*c) for c in configs) + answers * JUDGE_COST


def finals_cost(configs):
    return sum(144 * write_cost(*c) for c in configs) + (144 * len(configs) * JUDGES_PER_PIECE + 864) * JUDGE_COST


def cells(name):
    return re.findall(r"style: (\w+), brief: (\w+), length: (\w+), tone: (\w+)", run.read(f"config/{name}-cells.yaml"))


def piece_jobs(configs, cell_set):
    jobs = []
    for model, level in configs:
        for style, brief, length, tone in cells(cell_set):
            for reader in pilot.READERS:
                parts = (f"briefs/{reader}/{brief}.md", f"prompts/length-{length}.md", f"prompts/tone-{tone}.md")
                prompt_id = "-".join((style, brief, length, tone, reader))
                jobs.append({
                    "key": f"{model}__{level}__{prompt_id}", "model": MODELS[model], "level": level,
                    "system": None if style == "h0" else run.read(f"harnesses/{style}.md"),
                    "prompt": "\n\n".join(run.read(p).strip() for p in parts),
                    "reserve": write_reserve(model, level),
                    "extra": {"writer": model, "writer_level": level, "reader": reader, "style": style, "brief": brief,
                              "length": length, "tone": tone, "prompt_id": prompt_id, "baseline": True},
                })
    return jobs


def judge_job(key, piece, judge, variant=""):
    text = pilot.damage(piece["text"], variant) if variant in pilot.FAULTS else piece["text"]
    return {"key": "@".join(filter(None, [key, judge, variant])), "model": MODELS[judge], "level": JUDGE_LEVEL,
            "prompt": pilot.judge_prompt(piece, text), "reserve": 2 * max(JUDGING[judge]),
            "extra": {"piece": key, "judge": judge, "variant": variant}}


def pair_prompt(piece, first, second):
    facts = run.read("judge/facts.md")
    sections = [("BRIEF", run.read(f"briefs/{piece['reader']}/{piece['brief']}.md")),
                ("FACT SHEET", facts[facts.index("\n"):]), ("READER", pilot.reader_text(piece["reader"])),
                ("SCORING CRITERIA", pilot.criteria_text()), ("PIECE A", first), ("PIECE B", second)]
    return run.read("judge/pair.md") + "".join(f"\n=== {name} ===\n{body.strip()}\n" for name, body in sections)


def pair_jobs(pieces, top, judges):
    rng, used, jobs = random.Random(9), collections.Counter(), []
    by_prompt = {tuple(c): {p["prompt_id"]: k for k, p in pieces.items()
                            if (p["writer"], p["writer_level"]) == tuple(c) and p["text"].strip()} for c in top}
    for a, b in itertools.combinations(by_prompt, 2):
        allowed = [j for j in judges if COMPANY[j] not in (COMPANY[a[0]], COMPANY[b[0]])]
        for prompt_id in sorted(set(by_prompt[a]) & set(by_prompt[b])):
            judge = min(allowed, key=lambda j: (used[j], rng.random()))
            used[judge] += 1
            keys = (by_prompt[a][prompt_id], by_prompt[b][prompt_id])
            for order, (first, second) in enumerate((keys, keys[::-1])):
                jobs.append({"key": f"{prompt_id}__{a[0]}__{b[0]}__{order}", "model": MODELS[judge], "level": JUDGE_LEVEL,
                             "prompt": pair_prompt(pieces[first], pieces[first]["text"], pieces[second]["text"]),
                             "reserve": 2 * max(JUDGING[judge]),
                             "extra": {"first": first, "second": second, "judge": judge}})
    return jobs


def pair_verdict(record):
    try:
        better = str(run.answer_json(record)["better"]).strip()
    except (ValueError, KeyError, TypeError):
        return None
    return better if better in ("A", "B", "same") else None


class Stop(Exception):
    pass


class Runner:
    def __init__(self, local, out):
        self.local = {**local, "limit_usd": CAP_USD}
        self.out, self.raw = out, out / "raw"
        self.lock = threading.Lock()
        self.total, self.held, self.why, self.streak, self.pauses = run.spent(), 0.0, None, 0, 0
        # run.ask reads the whole ledger on every call, so keep the running total here instead.
        run.spent = lambda: self.total
        out.mkdir(parents=True, exist_ok=True)

    def log(self, text):
        print(f"{time.strftime('%F %T')} {text}", flush=True)

    def path(self, stage, key):
        return self.raw / stage / f"{key}.json"

    def record(self, stage, key):
        try:
            return json.loads(self.path(stage, key).read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            # A file cut off by a crash counts as missing and is asked for again.
            return None

    def load(self, stage):
        found = {p.stem: self.record(stage, p.stem) for p in sorted((self.raw / stage).glob("*.json"))}
        return {key: record for key, record in found.items() if record}

    def have(self, stage, job):
        record = self.record(stage, job["key"])
        text = f"{job['level']}\n{job['prompt']}" + (f"\n{job['system']}" if job.get("system") else "")
        return bool(record) and record["prompt_sha"] == hashlib.sha256(text.encode()).hexdigest()[:16]

    def keep(self, name, make):
        """A decision taken once, so that a restart takes the same one."""
        path = self.out / f"{name}.json"
        if not path.exists():
            path.write_text(json.dumps(make(), indent=1) + "\n")
        return json.loads(path.read_text())

    def one(self, stage, job):
        with self.lock:
            if self.why:
                return
            # Calls in flight hold their reserve, so together they cannot pass the cap.
            if self.total + self.held + job["reserve"] > CAP_USD:
                self.why = f"the next calls could pass the ${CAP_USD:.0f} cap"
                return
            self.held += job["reserve"]
        try:
            result = run.ask(self.local, stage, job["key"], job["model"], job["prompt"], job["level"],
                             job["extra"], job.get("system"), self.raw)
        except Exception as error:
            result = f"failed: {error!r}"
        with self.lock:
            self.held -= job["reserve"]
            if result.startswith("ok"):
                self.streak = 0
                record = self.record(stage, job["key"])
                cost = record["cost_usd"]
                if record["output_tokens"] is None:
                    # No token count came back: charge the reserve so the cap still holds.
                    cost = job["reserve"]
                    with run.LOCK, run.LEDGER.open("a") as ledger:
                        ledger.write(json.dumps({"stage": stage, "key": job["key"], "cost_usd": cost}) + "\n")
                self.total += cost
                if "WRONG MODEL" in result or "finish=" in result:
                    self.log(f"{stage} {job['key']} {result}")
            elif result.startswith("stopped"):
                self.why = result
            elif result.startswith("failed"):
                self.streak += 1
                self.log(f"{stage} {job['key']} {result[:300]}")
                if self.streak >= 5 and re.search(r"HTTP (401|402|403)|budget|spend limit|quota", result, re.I):
                    self.why = f"the gateway is refusing calls: {result[:200]}"
                elif self.streak >= 25:
                    self.streak, self.pauses = 0, self.pauses + 1
                    if self.pauses > 6:
                        self.why = f"calls keep failing: {result[:200]}"
                    else:
                        self.log("25 calls failed in a row, pausing 5 minutes")
                        time.sleep(300)

    def call_all(self, stage, jobs):
        """Makes the missing calls, three passes at most, and returns the jobs still without an answer."""
        jobs = list(jobs)
        random.Random(stage).shuffle(jobs)
        for attempt in (1, 2, 3):
            todo = [j for j in jobs if not self.have(stage, j)]
            if not todo:
                return []
            self.log(f"{stage}: {len(todo)} calls to make (pass {attempt}), ${self.total:.2f} spent")
            with cf.ThreadPoolExecutor(self.local["concurrency"]) as pool:
                running = [pool.submit(self.one, stage, j) for j in todo]
                for n, done in enumerate(cf.as_completed(running), 1):
                    done.result()
                    if n % 100 == 0:
                        self.log(f"{stage}: {n} of {len(todo)}, ${self.total:.2f} spent")
            if self.why:
                raise Stop(self.why)
        return [j for j in jobs if not self.have(stage, j)]

    def judge(self, stage, jobs, readable):
        """Asks again, twice at most, for answers that cannot be read."""
        self.call_all(stage, jobs)
        for _ in range(2):
            bad = [j for j in jobs if self.have(stage, j) and not readable(self.record(stage, j["key"]))]
            if not bad:
                return
            for job in bad:
                self.path(stage, job["key"]).unlink()
            self.log(f"{stage}: asking again for {len(bad)} unreadable answers")
            self.call_all(stage, bad)

    def write(self, stage, jobs):
        missing = self.call_all(stage, jobs)
        if len(missing) > 0.01 * len(jobs):
            raise Stop(f"{len(missing)} of {len(jobs)} pieces could not be written")
        pieces = {j["key"]: self.record(stage, j["key"]) for j in jobs if self.have(stage, j)}
        wrong = [p for p in pieces.values() if not run.same_model(self.local["model_ids"][p["model"]], p["answered_as"])]
        if len(wrong) > 0.01 * len(pieces):
            raise Stop(f"{len(wrong)} of {len(pieces)} pieces were answered by a different model than asked")
        return pieces

    def score(self, stage, pieces, judges, name):
        """Three judges a piece, with a substitute where an answer stays unreadable."""
        path = self.out / f"judges-{name}.json"
        assigned = self.keep(f"judges-{name}", lambda: assign(pieces, judges))

        def readable(record):
            return pilot.parse(record, pieces[record["piece"]]) is not None

        def answered(key, judge):
            record = self.record(stage, f"{key}@{judge}")
            return bool(record) and readable(record)

        self.judge(stage, [judge_job(k, pieces[k], j) for k, chosen in assigned.items() for j in chosen], readable)
        substitutes = {}
        for key, chosen in assigned.items():
            short = JUDGES_PER_PIECE - sum(answered(key, j) for j in chosen)
            others = [j for j in judges if j not in chosen and COMPANY[j] != COMPANY[pieces[key]["writer"]]]
            if short > 0:
                substitutes[key] = random.Random(key).sample(others, min(short, len(others)))
        if substitutes:
            for key, extra in substitutes.items():
                assigned[key] += extra
            path.write_text(json.dumps(assigned, indent=1) + "\n")
            self.judge(stage, [judge_job(k, pieces[k], j) for k, extra in substitutes.items() for j in extra], readable)


def assign(pieces, judges):
    """Never a judge from the writer's company, at least two companies, and an equal load."""
    rng, total, per, assigned = random.Random(5), collections.Counter(), collections.Counter(), {}
    order = sorted(k for k, p in pieces.items() if p["text"].strip())
    rng.shuffle(order)
    for key in order:
        writer, config = pieces[key]["writer"], (pieces[key]["writer"], pieces[key]["writer_level"])
        chosen = []
        for n in range(JUDGES_PER_PIECE):
            taken = {COMPANY[j] for j in chosen}
            allowed = [j for j in judges if COMPANY[j] != COMPANY[writer] and j not in chosen]
            if n == JUDGES_PER_PIECE - 1 and len(taken) == 1:
                allowed = [j for j in allowed if COMPANY[j] not in taken]
            low = min(total[j] for j in allowed)
            judge = min((j for j in allowed if total[j] <= low + 2),
                        key=lambda j: (per[config, j], total[j], rng.random()))
            chosen.append(judge)
            total[judge] += 1
            per[config, judge] += 1
        assigned[key] = chosen
    return assigned


def check_set(pieces):
    """The shared pieces, spread over the setups, with the ones to damage and to score twice."""
    rng, setups = random.Random(11), collections.defaultdict(list)
    for key in sorted(pieces):
        if pieces[key]["text"].strip():
            setups[pieces[key]["writer"], pieces[key]["writer_level"]].append(key)
    for keys in setups.values():
        rng.shuffle(keys)
    order = sorted(setups)
    rng.shuffle(order)
    rounds = itertools.zip_longest(*(setups[c] for c in order))
    shared = [k for k in itertools.chain.from_iterable(rounds) if k][:SHARED]
    faults, free = {}, list(shared)
    for fault in ("jargon", "false-claim", "shuffled"):
        fit = [k for k in free if fault != "jargon" or pieces[k]["reader"] in ("urban-running", "bike-commute")]
        for key in rng.sample(fit, min(FAULTY // 3, len(fit))):
            faults[key] = fault
            free.remove(key)
    return {"shared": shared, "faults": faults, "repeats": rng.sample(shared, min(REPEATS, len(shared)))}


def judge_check(pieces, records, chosen):
    answers = {name: pilot.parse(r, pieces[r["piece"]]) for name, r in records.items() if r["piece"] in pieces}

    def q(key, judge, variant=""):
        answer = answers.get("@".join(filter(None, [key, judge, variant])))
        return None if answer is None else pilot.quality(answer, pieces[key])

    table = {}
    for judge in MODELS:
        mine, others, gaps, caught = [], [], [], []
        for key in chosen["shared"]:
            own, rest = q(key, judge), pilot.mean([q(key, j) for j in MODELS if j != judge])
            if own is None or rest is None:
                continue
            mine.append(own)
            others.append(rest)
            if COMPANY[pieces[key]["writer"]] != COMPANY[judge]:
                gaps.append(own - rest)
        try:
            agreement = statistics.correlation(pilot.ranks(mine), pilot.ranks(others))
        except statistics.StatisticsError:
            agreement = 0.0
        for key, fault in chosen["faults"].items():
            before, after = answers.get(f"{key}@{judge}"), answers.get(f"{key}@{judge}@{fault}")
            criterion = pilot.FAULTS[fault][0]
            # A score of 1 cannot go lower, so it says nothing.
            if before and after and before["scores"][criterion] > 1:
                caught.append(after["scores"][criterion] < before["scores"][criterion])
        again = [abs(q(k, judge) - q(k, judge, "again")) for k in chosen["repeats"]
                 if q(k, judge) is not None and q(k, judge, "again") is not None]
        rate = sum(caught) / len(caught) if caught else 0.0
        table[judge] = {"strictness": pilot.mean(gaps) or 0.0, "agreement": agreement, "caught": sum(caught),
                        "faults": len(caught), "repeat_gap": pilot.mean(again),
                        "passed": agreement >= 0.4 and rate >= 0.8}
    return table


def rows(pieces, records, assigned, strictness):
    """One row per piece: judged quality, share of checks passed and cost."""
    out = {}
    for key, piece in pieces.items():
        base = {tag: piece[tag] for tag in TAGS} | {"cost": piece["cost_usd"] * LATER_PRICE.get(piece["model"], 1)}
        if not piece["text"].strip():
            out[key] = base | {"q": 1.0, "r": 0.0, "usable": False, "rules": {}, "heard": []}
            continue
        opinions = []
        for judge in assigned.get(key, []):
            record = records.get(f"{key}@{judge}")
            answer = pilot.parse(record, piece) if record else None
            if answer and len(opinions) < JUDGES_PER_PIECE:
                opinions.append((judge, answer))
        if len(opinions) < 2:
            continue
        q = statistics.fmean(min(5, max(1, pilot.quality(a, piece) - strictness.get(j, 0))) for j, a in opinions)
        fmt = checks.format_checks(piece["text"], piece["length"])
        given = checks.RULES_IN[piece["style"]]
        code = {r: ok for r, ok in checks.hard_rules(piece["text"]).items() if r in (given or checks.SHARED)}
        judged = {c["id"]: sum(a["broken"][c["id"]] for _, a in opinions) < 2 for c in pilot.judged_checks(piece)}
        hard = [ok for r, ok in code.items() if r in given]
        passed = [*fmt.values(), *hard, *(ok for c, ok in judged.items() if c.startswith("P") or c in given)]
        out[key] = base | {
            "q": q, "r": sum(passed) / len(passed), "usable": all(fmt.values()) and all(hard) and q >= 4,
            "rules": {**{f"format {n}": ok for n, ok in fmt.items()}, **code,
                      **{c: ok for c, ok in judged.items() if c.startswith("R")}},
            "heard": [a["tone"][0] for _, a in opinions],
        }
    return out


def overall(q, r):
    return 70 * (q - 1) / 4 + 30 * r


def by_setup(table):
    grouped = collections.defaultdict(dict)
    for row in table.values():
        grouped[row["writer"], row["writer_level"]][row["prompt_id"]] = row
    return dict(grouped)


def summary(group):
    values = list(group.values())
    q, r, cost, usable = (statistics.fmean(v[f] for v in values) for f in ("q", "r", "cost", "usable"))
    return {"q": q, "r": r, "overall": overall(q, r), "cost": cost, "usable": usable,
            "per_usable": cost / usable if usable else None, "n": len(values)}


def difference(a, b, value=lambda row: overall(row["q"], row["r"])):
    """Mean of a minus b on the same prompts, with a 95% interval from resampling prompts."""
    gaps = [value(a[i]) - value(b[i]) for i in sorted(set(a) & set(b))]
    rng = random.Random(1)
    means = sorted(statistics.fmean(rng.choices(gaps, k=len(gaps))) for _ in range(2000))
    return statistics.fmean(gaps), means[50], means[1949]


def as_good(one, best):
    return one["q"] >= best["q"] - MARGIN_Q and one["r"] >= best["r"] - MARGIN_R


def finalists(grouped):
    """One level a model (the cheapest as good as its best), the best of each company, and 3 value picks."""
    found = {setup: summary(group) for setup, group in grouped.items()}
    chosen = {}
    for model in MODELS:
        own = {c: s for c, s in found.items() if c[0] == model}
        if own:
            best = max(own.values(), key=lambda s: s["overall"])
            chosen[model] = min((c for c, s in own.items() if as_good(s, best)), key=lambda c: own[c]["cost"])
    picks = [max((c for m, c in chosen.items() if COMPANY[m] == company), key=lambda c: found[c]["overall"])
             for company in dict.fromkeys(COMPANY[m] for m in chosen)]
    top = max(found.values(), key=lambda s: s["overall"])
    rest = [c for c in chosen.values() if c not in picks]
    value = sorted((c for c in rest if as_good(found[c], top)), key=lambda c: found[c]["cost"])[:3]
    spare = sorted((c for c in rest if c not in value), key=lambda c: -found[c]["overall"])
    return picks + value + spare[:3 - len(value)]


def extra_high(grouped):
    gains = []
    for name, model in MODELS.items():
        high, medium = grouped.get((name, "high")), grouped.get((name, "medium"))
        if model["xhigh_offered"] == "true" and high and medium:
            gain, low, _ = difference(high, medium, lambda row: row["q"])
            if gain > MARGIN_Q and low > 0:
                gains.append((gain, name))
    return [name for _, name in sorted(gains, reverse=True)[:EXTRA_HIGH]]


def screen_rows(runner, strictness):
    assigned = {}
    for name in ("screen", "xhigh"):
        path = runner.out / f"judges-{name}.json"
        assigned |= json.loads(path.read_text()) if path.exists() else {}
    return rows(runner.load("screen-pieces"), runner.load("screen-scores"), assigned, strictness)


def pipeline(runner):
    checks.self_test()
    runner.log(f"projected total: ${runner.total + screen_cost() + finals_cost(estimate.PICKS):.0f} of ${CAP_USD:.0f}, "
               f"${runner.total:.2f} already spent")
    setups = [(name, level) for name, m in MODELS.items() for level in m["levels"]]
    screen = runner.write("screen-pieces", piece_jobs(setups, "screen"))

    chosen = runner.keep("check-set", lambda: check_set(screen))
    jobs = [judge_job(k, screen[k], j) for k in chosen["shared"] for j in MODELS]
    jobs += [judge_job(k, screen[k], j, fault) for k, fault in chosen["faults"].items() for j in MODELS]
    jobs += [judge_job(k, screen[k], j, "again") for k in chosen["repeats"] for j in MODELS]
    runner.judge("screen-scores", jobs, lambda r: pilot.parse(r, screen[r["piece"]]) is not None)
    table = runner.keep("judge-check", lambda: judge_check(screen, runner.load("screen-scores"), chosen))
    passing = [j for j in MODELS if table[j]["passed"]]
    runner.log(f"judges that passed: {len(passing)} of {len(MODELS)}; failed: {sorted(set(MODELS) - set(passing))}")
    if len({COMPANY[j] for j in passing}) < 3:
        raise Stop("fewer than 3 companies have a judge that passed the checks")
    strictness = {j: table[j]["strictness"] for j in MODELS}
    runner.score("screen-scores", screen, passing, "screen")

    def affordable():
        names = extra_high(by_setup(screen_rows(runner, strictness)))
        room = CAP_USD - runner.total - finals_cost(estimate.PICKS) - 10
        while names and sum(48 * (write_cost(n, "xhigh") + JUDGES_PER_PIECE * JUDGE_COST) for n in names) > room:
            names.pop()
        return names

    extra = runner.keep("extra-high", affordable)
    runner.log(f"extra high added for: {extra or 'none'}")
    if extra:
        try:
            more = runner.write("screen-pieces", piece_jobs([(n, "xhigh") for n in extra], "screen"))
            runner.score("screen-scores", more, passing, "xhigh")
        except Stop as error:
            if runner.why:
                raise
            runner.log(f"extra high left out: {error}")

    picks = [tuple(c) for c in runner.keep("finalists", lambda: finalists(by_setup(screen_rows(runner, strictness))))]
    projected = runner.total + finals_cost(picks)
    runner.log(f"finalists: {picks}; projected total ${projected:.0f}")
    if projected > CAP_USD and not (runner.raw / "finals-pieces").exists():
        raise Stop(f"the finals would bring the total to ${projected:.0f}, over the ${CAP_USD:.0f} cap")
    finals = runner.write("finals-pieces", piece_jobs(picks, "finals"))
    runner.score("finals-scores", finals, passing, "finals")

    def top_three():
        assigned = json.loads((runner.out / "judges-finals.json").read_text())
        found = {c: summary(g) for c, g in by_setup(rows(finals, runner.load("finals-scores"), assigned, strictness)).items()}
        return sorted(found, key=lambda c: -found[c]["overall"])[:3]

    top = runner.keep("top-three", top_three)
    runner.judge("pairs", pair_jobs(finals, top, passing), lambda r: pair_verdict(r) is not None)


def name_of(setup):
    return f"{setup[0]} {setup[1]}"


def usd(value):
    return "n/a" if value is None else f"${value:.4f}"


def read_jsonl(path):
    if not path.exists():
        return {}
    return {r.pop("key"): r for r in map(json.loads, path.read_text().splitlines())}


def report(runner):
    def decided(name):
        path = runner.out / f"{name}.json"
        return json.loads(path.read_text()) if path.exists() else None

    table = decided("judge-check")
    if not table or not decided("judges-screen"):
        print("Not enough has run yet to report.")
        return
    strictness = {j: table[j]["strictness"] for j in MODELS}
    screen = screen_rows(runner, strictness)
    finals = rows(runner.load("finals-pieces"), runner.load("finals-scores"), decided("judges-finals") or {}, strictness)

    # Setups run after the results were seen (scripts/extra.py): shown here, kept out of the official result.
    more = runner.out.parent / "extra"
    extra_pieces, extra_records, extra_pairs = (read_jsonl(more / f"extra-{n}.jsonl") for n in ("pieces", "scores", "pairs"))
    added = rows(extra_pieces, extra_records, json.loads((more / "judges-extra.json").read_text()), strictness) if extra_pieces else {}
    extras = set(by_setup(added))

    def label(setup):
        return name_of(setup) + (" (extra)" if setup in extras else "")

    def picks(groups):
        found = {c: summary(g) for c, g in groups.items()}
        ranked = sorted(found, key=lambda c: -found[c]["overall"])
        good = [c for c in ranked if as_good(found[c], found[ranked[0]])]
        value = min(good, key=lambda c: found[c]["cost"])
        lead = difference(groups[ranked[0]], groups[ranked[1]]) if len(ranked) > 1 else None
        lines = [f"- Highest score: **{label(ranked[0])}**"
                 + (f", tied with {label(ranked[1])}: the gap is too small to tell apart." if lead and lead[1] <= 0 else "."),
                 f"- As good as it: {', '.join(label(c) for c in good)}.",
                 f"- Cheapest that is as good: **{label(value)}**, {usd(found[value]['cost'])} a piece."]
        return found, ranked, lines

    out, ran = ["# Results", ""], {}
    if finals:
        groups = by_setup(finals)
        ran, ranked, lines = picks(groups)
        winner = ranked[0]
        official = ["## Official result", "", "As the protocol set it, from the finalists.", "", *lines]
        if added:
            official[2] = ("As the protocol set it, from the finalists only. Claude Sonnet 5.6 and Opus 5.6 at high are "
                           f"not in this list, so {name_of(winner)} tops it only with those two left out.")
            groups |= by_setup(added)
            ran, ranked, lines = picks(groups)
            out += ["## Best overall", "",
                    "Every setup that ran on the finals prompts. Claude Sonnet 5.6 and Opus 5.6 at high had the highest "
                    "first-round scores, but the selection rule left them out of the finals. They ran on the same prompts "
                    "afterwards, at the owner's request.", "", *lines, ""]
        out += official
        out += ["", f"## Leaderboard: all {len(ranked)} setups" if added else "## Finals", "",
                f"| Setup | Overall | Quality | Rules passed | Gap to {name_of(winner)} (95%) | Cost a piece | Cost per usable piece |",
                "|---|---|---|---|---|---|---|"]
        for c in ranked:
            s, gap = ran[c], difference(groups[c], groups[winner])
            out.append(f"| {label(c)} | {s['overall']:.1f} | {s['q']:.2f} | {s['r']:.0%} | "
                       f"{gap[0]:+.1f} ({gap[1]:+.1f} to {gap[2]:+.1f}) | {usd(s['cost'])} | {usd(s['per_usable'])} |")

    groups = by_setup(screen)
    found = {c: summary(g) for c, g in groups.items()}

    def in_finals(setup):
        if setup not in ran:
            return "not run"
        return f"{ran[setup]['overall']:.1f}" + (" (extra)" if setup in extras else "")

    out += ["", "## Every model", "",
            "Each model's best reasoning level in the first round (48 prompts), and every level of it that ran on the "
            "finals prompts (144). Scores are out of 100.", "",
            "| Model | Best level, first round | First-round score | Cost a piece | Finals score |", "|---|---|---|---|---|"]
    best = [max((c for c in found if c[0] == m), key=lambda c: found[c]["overall"]) for m in MODELS
            if any(c[0] == m for c in found)]
    for c in sorted(best, key=lambda c: -found[c]["overall"]):
        later = [f"{level}: {in_finals((c[0], level))}" for level in MODELS[c[0]]["levels"] if (c[0], level) in ran]
        out.append(f"| {c[0]} | {c[1]} | {found[c]['overall']:.1f} | {usd(found[c]['cost'])} | {', '.join(later) or 'not run'} |")

    out += ["", "## Within each company (first round)", "",
            "Every model and reasoning level. A tie means the 95% interval of the gap to the company's best includes zero."]
    for company in dict.fromkeys(COMPANY.values()):
        own = sorted((c for c in found if COMPANY[c[0]] == company), key=lambda c: -found[c]["overall"])
        if not own:
            continue
        tied = [c for c in own if c == own[0] or difference(groups[own[0]], groups[c])[1] <= 0]
        out += ["", f"### {company}", "", f"Best: {name_of(own[0])}. Cheapest tied with it: "
                f"{name_of(min(tied, key=lambda c: found[c]['cost']))}.", "",
                "| Setup | Overall | Quality | Rules passed | Cost a piece | Tied with best | Finals score |",
                "|---|---|---|---|---|---|---|"]
        out += [f"| {name_of(c)} | {found[c]['overall']:.1f} | {found[c]['q']:.2f} | {found[c]['r']:.0%} | "
                f"{usd(found[c]['cost'])} | {'yes' if c in tied else 'no'} | {in_finals(c)} |" for c in own]

    pool = [row for row in screen.values() if row["writer_level"] != "xhigh" or row["writer"].startswith("qwen")]
    out += ["", "## Style guides (first round)", "", "The six rules that H1, H2 and H3 share. H0 was given no rules.", "",
            "| Style guide | Shared rules followed | Quality short | Quality medium | Quality long |", "|---|---|---|---|---|"]
    for style in ("h0", "h1", "h2", "h3"):
        mine = [row for row in pool if row["style"] == style]
        kept = [row["rules"][r] for row in mine for r in checks.SHARED if r in row["rules"]]
        quality = [pilot.mean([row["q"] for row in mine if row["length"] == n]) for n in ("short", "medium", "long")]
        out.append(f"| {style.upper()} | {pilot.show(pilot.mean(kept) and 100 * pilot.mean(kept), 0)}% | "
                   + " | ".join(pilot.show(v) for v in quality) + " |")
    for tag, title in (("reader", "Reader"), ("length", "Length"), ("tone", "Tone"), ("brief", "Brief level")):
        out += ["", f"## By {title.lower()} (first round)", "", f"| {title} | Quality | Rules passed |", "|---|---|---|"]
        for value_ in sorted({row[tag] for row in pool}):
            mine = [row for row in pool if row[tag] == value_]
            out.append(f"| {value_} | {pilot.mean([r['q'] for r in mine]):.2f} | {pilot.mean([r['r'] for r in mine]):.0%} |")
    out.append("")
    for tone in ("thoughtful", "funny"):
        heard = [h for row in pool if row["tone"] == tone for h in row["heard"]]
        if heard:
            out.append(f"- {tone} asked: judges heard it in {heard.count(tone) / len(heard):.0%} of answers.")
    broken = collections.defaultdict(list)
    for row in pool:
        for rule, ok in row["rules"].items():
            if row["style"] != "h0" or rule.startswith("format"):
                broken[rule].append(ok)
    out += ["", "## Single rules (first round)", "", "Share of pieces that followed each.", "",
            ", ".join(f"{rule} {statistics.fmean(v):.0%}" for rule, v in sorted(broken.items())) + "."]

    verdicts = collections.defaultdict(collections.Counter)
    every = finals | added
    both_orders = [v for k, v in extra_pairs.items() if k[:-1] + str(1 - int(k[-1])) in extra_pairs]
    for record in [*runner.load("pairs").values(), *both_orders]:
        answer = pair_verdict(record)
        if not answer or record["first"] not in every or record["second"] not in every:
            continue
        sides = [label((every[k]["writer"], every[k]["writer_level"])) for k in (record["first"], record["second"])]
        tally = verdicts[tuple(sorted(sides))]
        tally["same" if answer == "same" else sides[answer == "B"]] += 1
        tally["first shown won"] += answer == "A"
    if verdicts:
        note = "Each prompt judged in both orders by a judge from neither company. A check on the ranking; it changes no score."
        if extra_pairs:
            note += (f" The extra stopped at its spending limit after {len(extra_pairs):,} of 1,152 comparisons; "
                     f"the {len(both_orders):,} with both orders are counted.")
        out += ["", "## Head to head", "", note, ""]
        for (a, b), tally in verdicts.items():
            total = tally[a] + tally[b] + tally["same"]
            out.append(f"- {a} won {tally[a]}, {b} won {tally[b]}, same {tally['same']}. "
                       f"The piece shown first won {tally['first shown won'] / total:.0%}.")

    out += ["", "## Judges", "",
            "| Judge | Strictness | Agreement | Faults caught | Repeat gap | Used |", "|---|---|---|---|---|---|"]
    out += [f"| {j} | {t['strictness']:.2f} | {t['agreement']:.2f} | {t['caught']} of {t['faults']} | "
            f"{pilot.show(t['repeat_gap'])} | {'yes' if t['passed'] else 'no'} |" for j, t in table.items()]

    everything = []
    for stage in ("screen-pieces", "screen-scores", "finals-pieces", "finals-scores", "pairs"):
        records = runner.load(stage)
        everything += records.values()
        if records:
            with (runner.out / f"{stage}.jsonl").open("w") as handle:
                handle.writelines(json.dumps({"key": k, **v}) + "\n" for k, v in records.items())
    extra_answers = [*extra_pieces.values(), *extra_records.values(), *extra_pairs.values()]
    everything += extra_answers
    wrong = sum(not run.same_model(runner.local["model_ids"][r["model"]], r["answered_as"]) for r in everything)
    cut = sum(r["finish_reason"] != "stop" for r in everything)
    ledger = [json.loads(line) for line in run.LEDGER.read_text().splitlines()]
    extra_cost = sum(e["cost_usd"] for e in ledger if e["stage"].startswith("extra-"))
    out += ["", "## The run", "",
            f"- {len(everything):,} answers kept" + (f", {len(extra_answers):,} of them from the extra" if extra_answers else "")
            + f". Answered by a different model than asked: {wrong}. Stopped before finishing: {cut}.",
            f"- First-round pieces with a score: {len(screen):,}. Finals: {len(finals):,}."
            + (f" Extra: {len(added):,}." if added else ""),
            f"- Spent in all, with the reviews and pilot: ${runner.total:.2f} of ${CAP_USD:.0f}"
            + (f", of which the extra was ${extra_cost:.2f}." if extra_cost else "."),
            "- Every piece and judge answer is in the `.jsonl` files here" + (" and in `../extra/`." if added else ".")]
    (runner.out / "report.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


def made_up(local, calls):
    """A stand-in for the gateway: pieces that fit the format, and judges that notice the planted faults."""
    pilot_pieces, pilot_scores = pilot.load("pieces").values(), pilot.load("scores").values()
    lengths = {n: run.read(f"prompts/length-{n}.md").strip() for n in checks.FORMATS}
    funny = run.read("prompts/tone-funny.md").strip()

    def number(*parts):
        return int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:8], 16)

    def piece(model, level, prompt):
        low, high, count, each = checks.FORMATS[next(n for n, t in lengths.items() if t in prompt)]
        size = (low + high) // 2 // (count * each)
        step = {"low": 0, "medium": 15, "high": 45 if number(model) % 2 else 18, "xhigh": 60}[level]
        grade = 280 + number(model) % 120 + step
        tone = "funny" if funny in prompt else "thoughtful"
        parts = []
        for p in range(count):
            first = f"Part {p} grade{grade} {tone} " + "coat " * (size - 4)
            parts.append(" ".join([first.strip() + "."] + [("Warm " + "coat " * (size - 1)).strip() + "."] * (each - 1)))
        return "\n\n".join(parts)

    def request(_, model, prompt, level, system=None):
        calls.append(model["id"])
        output = 800
        if prompt.startswith("You are scoring"):
            text = prompt.split("\n=== PIECE ===\n")[1]
            listed = prompt.split("\n=== CHECKS ===\n")[1].split("\n=== PIECE ===\n")[0]
            grade = int(re.search(r"grade(\d+)", text).group(1)) / 100
            score = min(4, max(2, round(grade + (number(model["id"], text) % 100 - 50) / 100)))
            scores = {c: score for c in pilot.weights() if c != "C5"}
            if "completely waterproof" in text:
                scores["C6"] = 1
            if "Dial in your CFM" in text:
                scores["C3"] = 1
            if not text.startswith("Part 0 "):
                scores["C7"] = 1
            answer = json.dumps({
                "scores": [{"id": c, "score": s, "quote": ""} for c, s in scores.items()],
                "tone": {"name": "funny" if " funny " in text else "thoughtful", "score": score},
                "checks": [{"id": c, "broken": number(text, c) % 10 == 0, "quote": ""}
                           for c in re.findall(r"^- (\w+):", listed, re.M)]})
            output = statistics.fmean(r["output_tokens"] for r in pilot_scores if r["judge"] == model["id"])
        elif prompt.startswith("Two pieces"):
            a, b = (int(g) for g in re.findall(r"=== PIECE [AB] ===\nPart 0 grade(\d+)", prompt))
            answer = json.dumps({"better": "same" if a == b else "A" if a > b else "B", "reason": ""})
            output = 400
        else:
            answer = piece(model["id"], level, prompt)
            known = [p["output_tokens"] for p in pilot_pieces if p["model"] == model["id"] and p["writer_level"] == level]
            output = statistics.fmean(known) if known else 4000
        usage = {"prompt_tokens": len(prompt) // 4, "completion_tokens": int(output)}
        return answer, usage, "stop", local["model_ids"][model["id"]]

    return request


def dry():
    local = json.loads(run.read("scripts/local.json"))
    calls, already = [], run.spent()
    out = pathlib.Path(tempfile.mkdtemp(prefix="windshell-dry-"))
    run.request = made_up(local, calls)
    run.LEDGER = out / "spend.jsonl"

    def start(spent, folder):
        run.LEDGER.write_text(json.dumps({"stage": "carried", "key": "", "cost_usd": spent}) + "\n")
        run.spent = lambda: spent
        return Runner(local, out / folder)

    runner = start(already, "full")
    pipeline(runner)
    report(runner)
    first = len(calls)
    for name in ("screen", "xhigh", "finals"):
        path = runner.out / f"judges-{name}.json"
        if not path.exists():
            continue
        assigned = json.loads(path.read_text())
        load = collections.Counter()
        for key, chosen in assigned.items():
            writer = COMPANY[key.split("__")[0]]
            assert writer not in {COMPANY[j] for j in chosen} and len({COMPANY[j] for j in chosen}) >= 2, (key, chosen)
            load.update(chosen)
        print(f"dry: {name}: {len(assigned)} pieces, judge load {min(load.values())} to {max(load.values())}")
    pipeline(runner)
    assert len(calls) == first, f"a restart made {len(calls) - first} calls again"
    calls.clear()
    broke = start(CAP_USD - 2, "cap")
    try:
        pipeline(broke)
        raise AssertionError("the cap did not stop the run")
    except Stop as error:
        assert broke.total <= CAP_USD, broke.total
        print(f"dry: cap holds: stopped at ${broke.total:.2f} ({error})")
    print(f"dry: ok. {first:,} calls, ${runner.total:.0f} at the pilot's token counts. Files in {out}")


def main():
    if sys.argv[1:] == ["dry"]:
        return dry()
    runner = Runner(json.loads(run.read("scripts/local.json")), run.ROOT / "results/full")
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
