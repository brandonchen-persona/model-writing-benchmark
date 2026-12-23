#!/usr/bin/env python3
"""Asks four judges to score pilot pieces again, this time with each tone defined.

It covers every somber piece and a third of the thoughtful ones, to see whether judges missed
the somber tone because they were never told what it means. `tone_check.py ratings` asks for a strength for each tone instead. Both ran against version 1.
"""
import json
import sys

import pilot
import run

JUDGES = ["claude-haiku-5-5", "claude-sonnet-5-6", "gpt-6-luna", "gpt-6.1-terra"]
ASKED = "Name the tone you hear: thoughtful, funny, somber or none."
TONES = ("thoughtful", "funny", "somber")
RATERS = ["claude-haiku-5-5", "gpt-6-luna", "gpt-6.1-terra"]


def chosen(pieces):
    somber = [k for k, p in pieces.items() if p["tone"] == "somber"]
    thoughtful = [k for k, p in pieces.items() if p["tone"] == "thoughtful"][::3]
    return somber, thoughtful


def rate_prompt(piece):
    """The judge prompt, asking how strongly each tone comes through instead of naming one."""
    prompt = pilot.judge_prompt(piece, piece["text"])
    start, end = prompt.index("2. C5 is scored"), prompt.index("\n3. For each check")
    meanings = "\n".join(run.read(f"prompts/tone-{t}.md").strip() for t in TONES)
    asked = ("2. C5 is scored this way, because you are not told which tone was asked for. Rate from 1 to 5 how strongly "
             "each of these tones comes through, where 1 is not at all and 5 is unmistakably. The tones mean:\n" + meanings)
    shape = '"tone": {"name": "", "score": 3}'
    assert shape in prompt
    return (prompt[:start] + asked + prompt[end:]).replace(shape, '"tone": {"thoughtful": 3, "funny": 1, "somber": 2}')


def ratings():
    local = json.loads(run.read("scripts/local.json"))
    pieces = pilot.load("pieces")
    somber, thoughtful = chosen(pieces)
    judges = [m for m in run.models() if m["id"] in RATERS]
    pilot.call_all(local, "tone-ratings", [
        {"key": f"{key}@{model['id']}", "model": model, "level": pilot.JUDGE_LEVEL, "prompt": rate_prompt(pieces[key]),
         "extra": {"piece": key, "judge": model["id"]}}
        for key in somber + thoughtful for model in judges])
    answers = pilot.load("tone-ratings")
    lines = ["# Tone ratings", "",
             "Judges rated how strongly each tone came through, 1 to 5, without being told which was asked for.", ""]
    for judge in RATERS:
        means = {}
        for label, keys in (("somber", somber), ("thoughtful", thoughtful)):
            values = []
            for key in keys:
                try:
                    values.append(float(run.answer_json(answers[f"{key}@{judge}"])["tone"]["somber"]))
                except (ValueError, KeyError, TypeError):
                    pass
            means[label] = (pilot.mean(values), sum(v >= 3 for v in values), len(values))
        lines.append(f"- {judge}. Somber rating on pieces asked to be somber: {means['somber'][0]:.2f} "
                     f"({means['somber'][1]} of {means['somber'][2]} rated 3 or more). On pieces asked to be thoughtful: "
                     f"{means['thoughtful'][0]:.2f} ({means['thoughtful'][1]} of {means['thoughtful'][2]}).")
    (pilot.OUT / "tone-ratings.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def main():
    local = json.loads(run.read("scripts/local.json"))
    pieces = pilot.load("pieces")
    somber, thoughtful = chosen(pieces)
    meanings = "\n".join(run.read(f"prompts/tone-{t}.md").strip() for t in TONES)
    defined = ASKED[:-1] + f", where these mean:\n{meanings}\n"
    jobs = []
    for key in somber + thoughtful:
        prompt = pilot.judge_prompt(pieces[key], pieces[key]["text"])
        assert ASKED in prompt
        for model in [m for m in run.models() if m["id"] in JUDGES]:
            jobs.append({"key": f"{key}@{model['id']}", "model": model, "level": pilot.JUDGE_LEVEL,
                         "prompt": prompt.replace(ASKED, defined),
                         "extra": {"piece": key, "judge": model["id"]}})
    pilot.call_all(local, "tone-check", jobs)

    answers = pilot.load("tone-check")
    first = pilot.load("scores")
    lines = ["# Tone check", "",
             "Times a judge named the somber tone, without and with the tones defined. "
             "Without is only the pieces that judge scored in the pilot.", ""]
    for judge in JUDGES:
        row = []
        for label, keys, source in (("somber pieces", somber, answers), ("thoughtful pieces", thoughtful, answers),
                                    ("somber pieces, undefined", somber, first)):
            heard = [pilot.parse(source[f"{k}@{judge}"], pieces[k]) for k in keys if f"{k}@{judge}" in source]
            heard = [a["tone"][0] for a in heard if a]
            row.append(f"{label}: {heard.count('somber')} of {len(heard)}")
        lines.append(f"- {judge}. " + "; ".join(row) + ".")
    (pilot.OUT / "tone-check.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ratings() if sys.argv[1:] == ["ratings"] else main()
