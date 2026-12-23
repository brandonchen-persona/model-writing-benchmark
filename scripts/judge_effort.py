#!/usr/bin/env python3
"""Tests whether Qwen and Neon can judge with less reasoning.

Usage: python3 scripts/judge_effort.py probe|measure
`probe` tries each way of lowering reasoning on one pilot piece. `measure` has both judges score six
pilot pieces at the lowest setting found and compares the cost with the pilot's, on the same pieces.
"""
import concurrent.futures as cf
import json
import sys

import pilot
import run

JUDGES = ["qwen3p8-2p4t-a95b", "gemini-4-neon"]
LOWEST = "minimal"
# The judge cost must fall by this much for the full run to fit under $500 with every piece judged.
NEEDED = 0.56
SETTINGS = {
    "qwen3p8-2p4t-a95b": {
        "none": "none",
        "minimal": "minimal",
        "disabled": {"thinking": {"type": "disabled"}},
        "template": {"chat_template_kwargs": {"enable_thinking": False}},
        "budget": {"thinking": {"type": "enabled", "budget_tokens": 1024}},
    },
    "gemini-4-neon": {
        "none": "none",
        "minimal": "minimal",
        "disabled": {"thinking": {"type": "disabled"}},
        "budget": {"thinking": {"type": "enabled", "budget_tokens": 128}},
    },
}


def job(pieces, key, judge, name, setting):
    return {"key": f"{key}@{judge}@{name}", "model": next(m for m in run.models() if m["id"] == judge),
            "level": setting, "prompt": pilot.judge_prompt(pieces[key], pieces[key]["text"]),
            "extra": {"piece": key, "judge": judge, "setting": name}}


def probe(local, pieces, shared):
    key = shared[0]
    jobs = [job(pieces, key, judge, name, setting) for judge in JUDGES for name, setting in SETTINGS[judge].items()]
    with cf.ThreadPoolExecutor(local["concurrency"]) as pool:
        running = {pool.submit(run.ask, local, "effort-probe", j["key"], j["model"], j["prompt"], j["level"],
                               j["extra"], None, pilot.OUT): j["key"] for j in jobs}
        for done in cf.as_completed(running):
            try:
                print(running[done], done.result(), flush=True)
            except Exception as error:
                print(running[done], f"failed: {error!r}"[:300], flush=True)


def measure(local, pieces, shared):
    keys = shared[1:7]
    pilot.call_all(local, "effort-test", [job(pieces, k, j, LOWEST, LOWEST) for k in keys for j in JUDGES])
    now, before = pilot.load("effort-test"), pilot.load("scores")
    lines = ["# Judging with less reasoning", "",
             "No setting tried turned reasoning off for Qwen3.8 or Neon (`effort-probe/`). Below, the lowest "
             f"setting, `{LOWEST}`, against the pilot's `low` on the same {len(keys)} pieces.", ""]
    for judge in JUDGES:
        low = [before[f"{k}@{judge}"] for k in keys]
        least = [now[f"{k}@{judge}@{LOWEST}"] for k in keys]
        was, cost = pilot.mean([r["cost_usd"] for r in low]), pilot.mean([r["cost_usd"] for r in least])
        lines.append(f"- {judge}: ${was:.4f} an answer at low, ${cost:.4f} at {LOWEST}, a saving of {1 - cost / was:.0%}. "
                     f"Reasoning tokens {pilot.mean([r['reasoning_tokens'] for r in low]):.0f} and "
                     f"{pilot.mean([r['reasoning_tokens'] for r in least]):.0f}.")
    lines += ["", f"A saving of about {NEEDED:.0%} was needed to fit the full run under $500 with every piece judged."]
    (pilot.OUT / "judge-effort.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    local = json.loads(run.read("scripts/local.json"))
    pieces = pilot.load("pieces")
    {"probe": probe, "measure": measure}[sys.argv[1]](local, pieces, pilot.plan()[2])


if __name__ == "__main__":
    main()
