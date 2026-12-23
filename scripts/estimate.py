#!/usr/bin/env python3
"""Cost and time of the full run, from the pilot's measurements, with judges assigned as they would be.

Makes no calls. Run from the repo root.
"""
import random
import sys

sys.path.insert(0, "scripts")
import pilot
import run

P, S = pilot.load("pieces"), pilot.load("scores")
models = run.models()
company = {m["id"]: m["company"] for m in models}
cost = {m["id"]: pilot.mean([r["cost_usd"] for r in S.values() if r["judge"] == m["id"]]) for m in models}
secs = {m["id"]: pilot.mean([r["seconds"] for r in S.values() if r["judge"] == m["id"]]) for m in models}
configs = {}
for p in P.values():
    configs.setdefault((p["model"], p["writer_level"]), []).append(p)
THREE = ("gemini-4-neon", "gpt-6.3-astra", "qwen3p8-2p4t-a95b")
# Stand-ins for the finalists, chosen to be on the expensive side.
PICKS = [("claude-opus-5-6", "high"), ("gpt-6.3-astra", "high"), ("gemini-4-neon", "high"),
         ("deepseek-v4p1-flash-1214", "high"), ("qwen3p8-2p4t-a95b", "xhigh"), ("gpt-6-luna", "medium"),
         ("gpt-6.1-terra", "medium"), ("claude-sonnet-5-6", "medium")]


def estimate(label, dropped=(), passes=2, share=False):
    panel = [m["id"] for m in models if m["id"] not in dropped]
    pieces = [(k, 48 * passes) for k in configs] + [(k, 144) for k in PICKS]
    writing = sum(n * pilot.mean([p["cost_usd"] for p in configs[k]]) for k, n in pieces)
    writing_s = sum(n * pilot.mean([p["seconds"] for p in configs[k]]) for k, n in pieces)
    order = [k[0] for k, n in pieces for _ in range(n)]
    rng = random.Random(1)
    rng.shuffle(order)
    used = {j: 0 for j in panel}
    for writer in order:
        taken = {company[writer]}
        chosen = []
        for n in range(3):
            allowed = [j for j in panel if company[j] != writer and j not in chosen]
            if not share:
                allowed = [j for j in allowed if company[j] not in taken]
            elif n == 2 and company[chosen[0]] == company[chosen[1]]:
                allowed = [j for j in allowed if company[j] != company[chosen[0]]]
            judge = min(allowed, key=lambda j: (used[j], company[j] in taken, rng.random()))
            chosen.append(judge)
            used[judge] += 1
            taken.add(company[judge])
    pair_calls = 900
    calls = {j: used[j] + 200 + pair_calls / len(panel) for j in panel}
    judging = sum(cost[j] * n for j, n in calls.items())
    hours = (writing_s + sum(secs[j] * n for j, n in calls.items())) / 3600
    total = writing + judging + run.spent()
    print(f"{label}: writing ${writing:.0f}, judging ${judging:.0f}, total with spent ${total:.0f}, "
          f"{len(order) + sum(calls.values()):,.0f} calls, {hours / 10:.0f}h at 10, {hours / 5:.0f}h at 5")
    top = sorted(used.items(), key=lambda kv: -kv[1])[:3]
    print("    busiest judges:", ", ".join(f"{j} {n} of {len(order)} pieces" for j, n in top))


estimate("As frozen")
estimate("Without the Neon, Astra and Qwen judges", THREE)
estimate("Without those judges, and two judges may share a company", THREE, share=True)
estimate("Screen run once", passes=1)
