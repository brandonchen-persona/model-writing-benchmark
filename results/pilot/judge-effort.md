# Judging with less reasoning

No setting tried turned reasoning off for Qwen3.8 or Neon (`effort-probe/`). Below, the lowest setting, `minimal`, against the pilot's `low` on the same 6 pieces.

- qwen3p8-2p4t-a95b: $0.0561 an answer at low, $0.0519 at minimal, a saving of 8%. Reasoning tokens 7895 and 7201.
- gemini-4-neon: $0.0439 an answer at low, $0.0433 at minimal, a saving of 1%. Reasoning tokens 1856 and 1864.

A saving of about 56% was needed to fit the full run under $500 with every piece judged.
