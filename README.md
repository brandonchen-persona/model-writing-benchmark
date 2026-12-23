# Model writing benchmark: windshells

Which is the cheapest model that writes as well as the best one? A test of Anthropic, OpenAI, Google, DeepSeek and Qwen models writing about windshell jackets for four kinds of reader.

**Status: complete. Version 3 (`v3`) ran on 23 December 2026 for $375.34, including the reviews and pilot. An extra test took the total to $428.63.**

## Result

- **Highest score:** GPT-6.3 Astra at low, 94.1 out of 100, about 2.6 cents a piece. The top four are within 1.4 points and their order is not firm.
- **Cheapest as good:** GPT-6.1 Terra at low, 89.7, about 0.35 cents a piece. GPT-6.2 Sol at low scores 93.4 for about 0.65 cents and keeps word limits better.
- **Extra test, added after the results:** Claude Sonnet 5.6 at high, left out of the finals by the selection rule, scored above every finalist (95.0, about 4.4 cents a piece). Counting it, GPT-6.2 Sol at low is the cheapest as good. See [the extra report](results/extra/report.md).

Read [what the results support](results/full/notes.md), then the [full report](results/full/report.md). The test is described in [BENCHMARK.md](BENCHMARK.md).

| Folder | What is in it |
|---|---|
| `briefs/` | Twelve briefs, exactly as they are sent |
| `harnesses/` | Three style guides and the rule list |
| `prompts/` | Length formats and tone lines |
| `judge/` | Fact sheet and full intent, seen by judges only |
| `rubric/` | Agreed criteria, source notes and seed criteria |
| `reviews/` | What each model was asked while agreeing the test, every answer and the votes |
| `config/` | Models, reasoning levels, prices, screen cells and finals cells |
| `scripts/` | The review runner, the code checks, the pilot and the full run |
| `results/` | Pieces, judge answers and reports for the pilot and the full run |
