# Read-back instructions

Each part is a separate call. Only the text under a heading is sent.

## Part A: one brief

Do not write the piece. Read the brief below and answer:
1. Who will read it? Answer "not stated" if the brief gives no clue.
2. What must the piece do? List only what the brief asks for.
3. What must it avoid?

Reply with JSON only, in this shape:
{"reader": "", "must": [""], "avoid": [""]}

## Part B: one style guide

A style guide follows, then numbered sentences. (The runner sends items for rules R01 to R06 with H1, and all items with H2 and H3.) Each sentence or short group of sentences stands alone as one paragraph. For each number, list the numbers of the rules it breaks. Do not rewrite anything.

Reply with JSON only, in this shape, with an empty list where nothing is broken:
{"answers": [{"n": 1, "rules": [3]}, {"n": 2, "rules": []}]}
