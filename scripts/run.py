#!/usr/bin/env python3
"""Sends the review stages to every model and saves each answer under reviews/results/.

Usage: python3 scripts/run.py probe|propose|vote|tally|review|revote|tally-changes|readback-a|readback-b|score-readback|vote-formula|tally-formula|vote-wording|tally-wording

Gateway settings come from scripts/local.json, which is not committed. See local.example.json.
Finished calls are skipped on a rerun unless their prompt changed.
"""
import concurrent.futures as cf
import hashlib
import http.client
import json
import pathlib
import random
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "reviews/results"
LEDGER = RESULTS / "spend.jsonl"
LOCK = threading.Lock()


def read(path):
    return (ROOT / path).read_text()


def models():
    found = []
    for row in re.findall(r"^  - \{(.*)\}$", read("config/models.yaml"), re.M):
        entry = {}
        for key, value in re.findall(r"(\w+): (\[[^\]]*\]|[^,]+)", row):
            entry[key] = [v.strip() for v in value[1:-1].split(",")] if value.startswith("[") else value.strip()
        found.append(entry)
    return found


def spent():
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(line)["cost_usd"] for line in LEDGER.read_text().splitlines())


def short_name(name):
    return (name or "").split("/")[-1]


def same_model(requested, answered):
    plain = lambda s: re.sub(r"[^a-z0-9]", "", short_name(s).lower())
    return bool(answered) and plain(requested) in plain(answered)


def request(local, model, prompt, level, system=None):
    token = subprocess.run(local["token_command"], capture_output=True, text=True, check=True, timeout=20).stdout.strip()
    body = {
        "model": local["model_ids"][model["id"]],
        "messages": ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}],
        # A dict sends other reasoning fields in place of the effort level.
        **(level if isinstance(level, dict) else {"reasoning_effort": level}),
        "max_tokens": 60000,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json", "User-Agent": "windshell-bench"}
    req = urllib.request.Request(local["base_url"] + "/chat/completions", json.dumps(body).encode(), headers)
    parts, usage, finish = [], {}, None
    with urllib.request.urlopen(req, timeout=300) as response:
        answered = response.headers.get(local.get("answered_header", ""))
        for raw in response:
            line = raw.decode().strip()
            if not line.startswith("data:") or line == "data: [DONE]":
                continue
            chunk = json.loads(line[5:])
            if chunk.get("error"):
                raise RuntimeError(f"stream error: {chunk['error']}")
            answered = answered or chunk.get("model")
            usage = chunk.get("usage") or usage
            for choice in chunk.get("choices", []):
                parts.append((choice.get("delta") or {}).get("content") or "")
                finish = choice.get("finish_reason") or finish
    if finish is None:
        raise RuntimeError("the stream ended without an answer")
    return "".join(parts), usage, finish, answered


def ask(local, stage, key, model, prompt, level, extra=None, system=None, root=RESULTS):
    path = root / stage / f"{key}.json"
    sha = hashlib.sha256((f"{level}\n{prompt}" + (f"\n{system}" if system else "")).encode()).hexdigest()[:16]
    if path.exists() and json.loads(path.read_text()).get("prompt_sha") == sha:
        return "kept"
    if spent() >= local["limit_usd"]:
        return "stopped: spending limit"
    for attempt in range(4):
        started = time.time()
        try:
            text, usage, finish, answered = request(local, model, prompt, level, system)
            break
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace")[:300]
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                return f"failed: HTTP {error.code} {detail}"
            time.sleep(float(error.headers.get("Retry-After") or 10 * 2 ** attempt))
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError, RuntimeError) as error:
            if attempt == 3:
                return f"failed: {error}"
            time.sleep(10 * 2 ** attempt)
    cost = (usage.get("prompt_tokens", 0) * float(model["input"]) + usage.get("completion_tokens", 0) * float(model["output"])) / 1e6
    record = {
        "model": model["id"],
        "level": level,
        "answered_as": short_name(answered),
        "input_tokens": usage.get("prompt_tokens"),
        "output_tokens": usage.get("completion_tokens"),
        "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        "cost_usd": round(cost, 6),
        "finish_reason": finish,
        "seconds": round(time.time() - started, 1),
        "prompt_sha": sha,
        **(extra or {}),
        "text": text,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n")
    with LOCK, LEDGER.open("a") as ledger:
        ledger.write(json.dumps({"stage": stage, "key": key, "cost_usd": record["cost_usd"]}) + "\n")
    flags = []
    if not same_model(local["model_ids"][model["id"]], answered):
        flags.append("WRONG MODEL")
    if finish != "stop" or not text.strip():
        flags.append(f"finish={finish} chars={len(text)}")
    return f"ok {record['seconds']}s out={record['output_tokens']} reasoning={record['reasoning_tokens']} ${cost:.4f} as={record['answered_as']} {' '.join(flags)}"


def readback_items():
    pattern = r'\{id: (\w+), rule: (\w+), expect: (\w+), text: "(.*)"\}'
    return [dict(zip(("id", "rule", "expect", "text"), m)) for m in re.findall(pattern, read("reviews/readback-items.yaml"))]


def materials():
    paths = sorted(ROOT.glob("briefs/*/*.md")) + sorted(ROOT.glob("harnesses/h*.md")) + sorted(ROOT.glob("prompts/*.md"))
    paths += [ROOT / "judge/facts.md", ROOT / "judge/intent.md", ROOT / "rubric/agreed.md"]
    return "\n".join(f"=== {p.relative_to(ROOT)} ===\n{p.read_text()}" for p in paths)


def jobs(stage):
    """Yields (key, model, prompt, level, extra)."""
    instructions = "reviews/instructions/"
    for model in models():
        name, level = model["id"], model["default"]
        if stage == "probe":
            yield name, model, "Reply with the single word ready.", level, None
        elif stage == "propose":
            yield name, model, read(instructions + "1-propose-criteria.md") + "\n" + read("rubric/sources.md"), level, None
        elif stage == "vote":
            yield name, model, read(instructions + "2-vote-criteria.md") + "\n" + read("reviews/merged-criteria.md"), level, None
        elif stage == "vote-formula":
            yield name, model, read(instructions + "5-vote-formula.md").replace("{CRITERIA}", read("rubric/agreed.md")), level, None
        elif stage == "vote-wording":
            yield name, model, read(instructions + "6-vote-formula-wording.md"), level, None
        elif stage == "review":
            yield name, model, read(instructions + "3-review-materials.md") + "\n" + materials(), level, None
        elif stage == "revote":
            yield name, model, read("reviews/merged-changes.md") + "\n" + materials(), level, None
        elif stage in ("readback-a", "readback-b"):
            part_a, part_b = re.split(r"^## Part [AB].*$", read(instructions + "4-read-back.md"), flags=re.M)[1:]
            low = model["levels"][0]
            if stage == "readback-a":
                for brief in sorted(ROOT.glob("briefs/*/*.md")):
                    key = f"{name}__{brief.parent.name}-{brief.stem}"
                    yield key, model, part_a.strip() + "\n\n---\n\n" + brief.read_text(), low, None
            else:
                for guide in ("h1", "h2", "h3"):
                    items = [i for i in readback_items() if guide != "h1" or i["rule"] <= "R06"]
                    random.Random(guide).shuffle(items)
                    listed = "\n\n".join(f"{n}. {i['text']}" for n, i in enumerate(items, 1))
                    prompt = f"{part_b.strip()}\n\n---\n\n{read(f'harnesses/{guide}.md')}\n---\n\n{listed}\n"
                    yield f"{name}__{guide}", model, prompt, low, {"items": [i["id"] for i in items]}
        else:
            raise SystemExit(f"unknown stage {stage}")


def answer_json(record):
    text = record["text"]
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def by_company(votes, value):
    """Averages value() over each company's models, then over the companies."""
    companies = {}
    for model, vote in votes:
        companies.setdefault(model["company"], []).append(value(vote))
    return sum(sum(v) / len(v) for v in companies.values()) / len(companies)


def answers(stage):
    return [(m, answer_json(json.loads(read(f"reviews/results/{stage}/{m['id']}.json")))) for m in models()]


def companies_in_favour(votes, said_yes):
    """Each company votes by majority of its models, the tiebreak model deciding an even split."""
    favour = []
    for company in sorted({m["company"] for m, _ in votes}):
        members = [(m, v) for m, v in votes if m["company"] == company]
        yes = sum(said_yes(v) for _, v in members)
        if yes * 2 == len(members):
            yes += 0.5 if any(m.get("tiebreak") and said_yes(v) for m, v in members) else -0.5
        if yes * 2 > len(members):
            favour.append(company)
    return favour


def tally_changes():
    votes = answers("revote")
    lines = ["# Vote on the changes", "", "Changes are listed in merged-changes.md. One is applied when 3 of the 5 companies vote yes.", ""]
    for change in re.findall(r"^(M\d+)\.", read("reviews/merged-changes.md"), re.M):
        def said_yes(vote, change=change):
            return next(x["vote"] for x in vote["votes"] if x["id"] == change) == "yes"
        count = len(companies_in_favour(votes, said_yes))
        models_yes = sum(said_yes(v) for _, v in votes)
        lines.append(f"- {change}: {'applied' if count >= 3 else 'not applied'}, {count} of 5 companies, {models_yes} of {len(votes)} models")
    (ROOT / "reviews/change-votes.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def tally_formula():
    votes = answers("vote-formula")
    added = companies_in_favour(votes, lambda v: v["add"] == "yes")
    line = companies_in_favour(votes, lambda v: v["brief_line"] == "yes")
    weight = by_company(votes, lambda v: v["weight"] if v["add"] == "yes" else 0)
    lines = [
        "# Vote on a score for formulaic writing", "",
        "The question is in instructions/5-vote-formula.md. It passes when 3 of the 5 companies vote yes.", "",
        f"- Add it: {len(added)} of 5 companies ({', '.join(added) or 'none'}), {sum(v['add'] == 'yes' for _, v in votes)} of {len(votes)} models.",
        f"- Weight, averaged by company with a no counting as 0: {weight:.1f}.",
        f"- Line in the detailed briefs: {len(line)} of 5 companies.", "",
    ]
    lines += [f"- {m['id']}: {v['add']}, {v['weight']}. {v['reason']}" for m, v in votes]
    (ROOT / "reviews/formula-vote.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    for m, v in votes:
        if v.get("new_wording"):
            print(f"-- {m['id']} wording: {v['new_wording']}")


def tally_wording():
    votes = answers("vote-wording")
    for_b = companies_in_favour(votes, lambda v: v["choice"] == "B")
    models_b = sum(v["choice"] == "B" for _, v in votes)
    line = f"- Wording: the tighter version B was chosen by {len(for_b)} of 5 companies and {models_b} of {len(votes)} models."
    path = ROOT / "reviews/formula-vote.md"
    path.write_text(re.sub(r"(- Line in the detailed briefs: .*\n)", r"\1" + line + "\n", path.read_text()))
    print(line)


def rule_numbers(guide):
    """Maps each rule ID to its number in a style guide, which lists them by strength."""
    shared = ["R01", "R02", "R03", "R04", "R05", "R06"]
    full = ["R01", "R02", "R07", "R08", "R09", "R10", "R03", "R04", "R11", "R12", "R13", "R14", "R05", "R06", "R15", "R16", "R17", "R18"]
    return {rule: n for n, rule in enumerate(shared if guide == "h1" else full, 1)}


def score_readback():
    items = {i["id"]: i for i in readback_items()}
    wrong = {}
    for path in sorted((RESULTS / "readback-b").glob("*.json")):
        record = json.loads(path.read_text())
        model, guide = path.stem.split("__")
        try:
            marked = {int(a["n"]): {int(r) for r in a["rules"]} for a in answer_json(record)["answers"]}
        except (ValueError, KeyError, TypeError):
            print("unreadable", path.stem)
            continue
        for n, item_id in enumerate(record["items"], 1):
            item = items[item_id]
            flagged = rule_numbers(guide)[item["rule"]] in marked.get(n, set())
            if n not in marked or flagged != (item["expect"] == "break"):
                wrong.setdefault((item["rule"], item["expect"], item_id), []).append(f"{model}/{guide}")
    for (rule, expect, item_id), who in sorted(wrong.items()):
        print(f"{rule} {item_id} should {expect}: {len(who)} wrong: {', '.join(who)}")
    print(f"{len(wrong)} sentences were misread by at least one model")
    for path in sorted((RESULTS / "readback-a").glob("*.json"), key=lambda p: p.stem.split("__")[::-1]):
        model, brief = path.stem.split("__")
        try:
            read_back = answer_json(json.loads(path.read_text()))
        except ValueError:
            print("unreadable", path.stem)
            continue
        if brief.endswith("b2"):
            print(brief, model[:14], "|", read_back["reader"])
        if brief.endswith("b3"):
            print(brief, model[:14], "|", read_back["reader"], "|", "; ".join(read_back["must"]))


def tally():
    votes = answers("vote")
    rows = {}
    for cid, title, definition, anchors in re.findall(r"^(C\d+)\. \*\*(.+?)\.\*\* (.+)\n(1: .+)$", read("reviews/merged-criteria.md"), re.M):
        def kept_by(vote, cid=cid):
            return next(c["vote"] for c in vote["criteria"] if c["id"] == cid) != "drop"
        keeping = companies_in_favour(votes, kept_by)
        def weight(vote, cid=cid):
            total = sum(c["weight"] for c in vote["criteria"]) or 1
            return next(100 * c["weight"] / total for c in vote["criteria"] if c["id"] == cid)
        rows[cid] = (title, definition, anchors, keeping, by_company(votes, weight))
    kept = {cid: row for cid, row in rows.items() if len(row[3]) >= 3}
    scale = 100 / sum(row[4] for row in kept.values())
    share = by_company(votes, lambda v: v["quality_share"])
    quality = by_company(votes, lambda v: v["quality_margin"])
    rules = by_company(votes, lambda v: v["rules_margin"])
    lines = ["# Agreed criteria", "", "Voted by all 13 models, one vote per company. Scores run from 1 to 5.", ""]
    for cid, (title, definition, anchors, keeping, w) in kept.items():
        lines += [f"## {cid}. {title} (weight {w * scale:.1f})", "", definition, "", anchors, ""]
    dropped = [f"{title} ({len(k)} of 5 companies kept it)" for cid, (title, _, _, k, _) in rows.items() if cid not in kept]
    lines += [
        "## Final score and ties",
        "",
        f"- Judged quality counts {share:.0f} points and following the rules {100 - share:.0f}.",
        f"- A setup counts as just as good as the best if it is within {quality:.2f} quality points and {rules:.1f} percentage points of rules passed.",
        f"- Dropped: {', '.join(dropped) if dropped else 'none'}.",
    ]
    (ROOT / "reviews/criteria-votes.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    for m, v in votes:
        changes = [f"{c['id']} {c['vote']}: {c.get('new_wording') or c.get('reason')}" for c in v["criteria"] if c["vote"] != "keep"]
        print(f"-- {m['id']} share={v['quality_share']} margins={v['quality_margin']}/{v['rules_margin']}", *changes, sep="\n   ")


def main():
    stage = sys.argv[1]
    offline = {"tally": tally, "tally-changes": tally_changes, "score-readback": score_readback, "tally-formula": tally_formula, "tally-wording": tally_wording}
    if stage in offline:
        return offline[stage]()
    local = json.loads(read("scripts/local.json"))
    with cf.ThreadPoolExecutor(local["concurrency"]) as pool:
        running = {pool.submit(ask, local, stage, key, model, prompt, level, extra): key for key, model, prompt, level, extra in jobs(stage)}
        for done in cf.as_completed(running):
            try:
                print(running[done], done.result(), flush=True)
            except Exception as error:
                print(running[done], "failed:", repr(error), flush=True)
    print(f"{stage} finished. Spent so far: ${spent():.2f} of ${local['limit_usd']}")


if __name__ == "__main__":
    main()
