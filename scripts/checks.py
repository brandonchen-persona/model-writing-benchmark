#!/usr/bin/env python3
"""Code checks on a piece: the format lines and the style rules that code can read.

Running this file tests the checks on labelled samples.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
ABBREVIATIONS = {"e.g.", "i.e.", "etc.", "vs.", "approx.", "mr.", "mrs.", "ms.", "dr.", "st.", "a.m.", "p.m."}
ACRONYMS = {"DWR", "PDF", "GPS", "LED", "USB", "PFAS", "PFC", "CFM", "MVTR", "UPF", "FKT"}
BANNED = re.compile(
    r"\b(delv(e|es|ed|ing)|elevat(e|es|ed|ing)|seamless(ly)?|unleash(es|ed|ing)?|unlock(s|ed|ing)?|ultimate"
    r"|robust(ly|ness)?|leverag(e|es|ed|ing)|crucial(ly)?|game[- ]changers?|furthermore|moreover"
    r"|look no further|when it comes to)\b",
    re.I,
)
END = r"[.!?]+[\"'\u201d\u2019)\]]*"
# length: fewest words, most words, paragraphs, sentences in each
FORMATS = {"short": (120, 170, 3, 3), "medium": (280, 360, 3, 6), "long": (650, 800, 6, 7)}
SHARED = ["R01", "R02", "R03", "R04", "R05", "R06"]
ALL = SHARED + [f"R{n:02}" for n in range(7, 19)]
RULES_IN = {"h0": [], "h1": SHARED, "h2": ALL, "h3": ALL}
HARD = ["R01", "R02", "R07", "R08", "R09", "R10"]


def words(text):
    return [w for w in text.split() if re.search(r"[A-Za-z0-9]", w)]


def paragraphs(text):
    return [p.strip() for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]


def sentences(paragraph):
    found, start = [], 0
    for end in re.finditer(END + r"(?=\s|$)", paragraph):
        chunk = paragraph[start:end.end()].strip()
        if chunk.split()[-1].lower().lstrip("\"'(\u201c") in ABBREVIATIONS:
            continue
        found.append(chunk)
        start = end.end()
    if paragraph[start:].strip():
        found.append(paragraph[start:].strip())
    return found


def format_checks(text, length):
    low, high, count, each = FORMATS[length]
    parts = paragraphs(text)
    marked = any(re.match(r"\s*(#{1,6}\s|[-*\u2022]\s|\d+[.)]\s|\*\*|__)", line) for line in text.splitlines())
    preamble = re.match(r"\s*(here(\u2019|')?s (a|the|your)|here is|sure[,!]|certainly[,!]|title:)", text, re.I)
    afterword = re.search(r"(word count|\(\s*\d+ words\s*\)|let me know|hope this helps)", parts[-1] if parts else "", re.I)
    return {
        "words": low <= len(words(text)) <= high,
        "shape": len(parts) == count and all(len(sentences(p)) == each for p in parts),
        "plain": not marked and all(re.search(END + r"$", p) for p in parts),
        "only": not preamble and not afterword,
    }


def hard_rules(text):
    """True means the rule was followed."""
    shouted = set(re.findall(r"\b[A-Z]{3,}\b", text)) - ACRONYMS
    emoji = any(ord(c) >= 0x1F000 or 0x2600 <= ord(c) <= 0x27BF for c in text)
    return {
        "R01": not re.search(r"[\u2012-\u2015]|--|\s-\s", text),
        "R02": not BANNED.search(text),
        "R07": "!" not in text and not emoji and not shouted,
        "R08": not re.search(r"[;()]", text),
        "R09": all(len(words(s)) <= 30 for p in paragraphs(text) for s in sentences(p)),
        "R10": "?" not in text,
    }


def flags(text):
    """Passages a judge should look at for the rules that code cannot settle."""
    found = {}
    parts = [sentences(p) for p in paragraphs(text)]
    every = [s for p in parts for s in p]
    hedge = r"\b(may|might|can|could|possibly|perhaps|potentially|often|somewhat)\b"
    checks = {
        "R03": [s for s in every if re.search(r"\b(not just|not only|isn'?t about|is not about|less about)\b", s, re.I)],
        "R04": [p[-1] for p in parts if p and re.match(r"(In short|So\b|Either way|That is)", p[-1])],
        "R11": [p[0] for p in parts if p and re.match(r"(Whether you|Picture this|Imagine)", p[0])],
        "R12": [s for s in every if re.search(r"\b[\w-]+, [\w-]+,? and [\w-]+\b", s)],
        "R13": [s for s in every if any(len(re.findall(hedge, c, re.I)) >= 2 for c in re.split(r"[,;:]", s))],
        "R14": [s for s in every if re.search(r":\s+\S", s)],
    }
    for rule, quotes in checks.items():
        if quotes:
            found[rule] = quotes[:3]
    return found


def self_test():
    pattern = r'\{id: (\w+), rule: (\w+), expect: (\w+), text: "(.*)"\}'
    samples = re.findall(pattern, (ROOT / "reviews/readback-items.yaml").read_text())
    tested = 0
    for item, rule, expect, text in samples:
        if rule not in HARD:
            continue
        assert hard_rules(text)[rule] == (expect == "pass"), (item, rule, expect, text)
        tested += 1
    for rule, text in [("R03", "It is not just warm. It is light."), ("R04", "We open at nine. So come at nine."),
                       ("R11", "Imagine a quiet street."), ("R12", "It is small, light and cheap."),
                       ("R13", "This might possibly help."), ("R14", "The best part: it fits.")]:
        assert rule in flags(text), (rule, text)
    assert flags("The shop opens at nine.") == {}
    assert len(sentences("Bring a layer, e.g. a shirt. It is 3.5 miles. \"Go.\" Then stop")) == 4
    one = "The cafe opens early and the bread is warm by nine in the morning most days of the week. "
    piece = "\n\n".join([(one * 3).strip()] * 3)
    assert format_checks(piece, "short") == {"words": False, "shape": True, "plain": True, "only": True}, format_checks(piece, "short")
    short = "\n\n".join([("The cafe opens early and the bread is still warm by nine most days. " * 3).strip()] * 3)
    assert all(format_checks(short, "short").values()), (len(words(short)), format_checks(short, "short"))
    assert not format_checks("Here is your piece.\n\n" + short, "short")["only"]
    assert not format_checks("# A title\n\n" + short, "short")["plain"]
    print(f"checks pass: {tested} labelled rule samples and the format samples")


if __name__ == "__main__":
    self_test()
