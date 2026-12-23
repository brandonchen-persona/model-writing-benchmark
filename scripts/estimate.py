#!/usr/bin/env python3
"""Cost and time of the screen and finals, from the pilot's measurements, with judges assigned as they would be.

Makes no calls. Run from the repo root.
"""
import random

import pilot
import run

P, S = pilot.load("pieces"), pilot.load("scores")
models = run.models()
company = {m["id"]: m["company"] for m in models}
cost = {j: pilot.mean([r["cost_usd"] for r in S.values() if r["judge"] == j]) for j in company}
secs = {j: pilot.mean([r["seconds"] for r in S.values() if r["judge"] == j]) for j in company}
configs = {}
for p in P.values():
    configs.setdefault((p["model"], p["writer_level"]), []).append(p)
# Stand-ins for the finalists, chosen to be on the expensive side.
PICKS = [("claude-opus-5-6", "high"), ("gpt-6.3-astra", "high"), ("gemini-4-neon", "high"),
         ("deepseek-v4p1-flash-1214", "high"), ("qwen3p8-2p4t-a95b", "xhigh"), ("gpt-6-luna", "medium"),
         ("gpt-6.1-terra", "medium"), ("claude-sonnet-5-6", "medium")]
SHARED_SET, JUDGE_CHECKS, PAIRS = 150, 50, 900


def estimate(label, runs_written=2, runs_judged=1, share=True):
    """share: two of a piece's three judges may come from one company."""
    pieces = [(k, "screen", n) for k in configs for n in range(1, runs_written + 1) for _ in range(48)]
    pieces += [(k, "finals", 1) for k in PICKS for _ in range(144)]
    writing = sum(pilot.mean([p["cost_usd"] for p in configs[k]]) for k, _, _ in pieces)
    seconds = sum(pilot.mean([p["seconds"] for p in configs[k]]) for k, _, _ in pieces)
    rng = random.Random(1)
    rng.shuffle(pieces)
    used = {j: 0 for j in company}
    for key, stage, n in pieces:
        if stage == "screen" and n > runs_judged:
            continue
        chosen = []
        for _ in range(3):
            taken = {company[c] for c in chosen}
            allowed = [j for j in company if company[j] != company[key[0]] and j not in chosen]
            if not share or (len(chosen) == 2 and len(taken) == 1):
                allowed = [j for j in allowed if company[j] not in taken]
            judge = min(allowed, key=lambda j: (used[j], company[j] in taken, rng.random()))
            chosen.append(judge)
            used[judge] += 1
    calls = {j: used[j] + SHARED_SET + JUDGE_CHECKS + PAIRS / len(company) for j in company}
    judging = sum(cost[j] * n for j, n in calls.items())
    hours = (seconds + sum(secs[j] * n for j, n in calls.items())) / 3600
    print(f"{label}: writing ${writing:.0f}, judging ${judging:.0f}, total with ${run.spent():.0f} spent "
          f"${writing + judging + run.spent():.0f}. {len(pieces):,} pieces, {len(pieces) + sum(calls.values()):,.0f} calls, "
          f"{hours / 10:.0f} to {hours / 5:.0f} hours. Each judge scores {min(used.values())} to {max(used.values())} pieces.")


if __name__ == "__main__":
    estimate("Version 2: both screen runs written, the first judged")
    estimate("Second screen run not written", runs_written=1)
    estimate("Version 1 as frozen", runs_judged=2, share=False)
