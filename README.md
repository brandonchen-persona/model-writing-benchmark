# Model writing benchmark: windshells

Which is the cheapest model that writes as well as the best one? A test of Anthropic, OpenAI, Google, DeepSeek and Qwen models writing about windshell jackets for four kinds of reader.

**Status: complete. Version 3 (`v3`) ran on 23 December 2026 for $375.34, including the reviews and pilot. An extra test took the total to $428.63.**

## Result

- **Highest score:** Claude Sonnet 5.6 at high, 95.0 out of 100, about 4.4 cents a piece. Claude Opus 5.6 at high (94.5) is too close to separate from it.
- **Cheapest as good:** GPT-6.2 Sol at low, 93.4, about 0.65 cents a piece.
- **Official result, from the finalists only:** GPT-6.3 Astra at low scored highest (94.1), and GPT-6.1 Terra at low was the cheapest within the margins (89.7, about 0.35 cents). The selection rule kept both Claude setups at high out of the finals, so they ran afterwards on the same prompts, after the results had been seen. See [the extra report](results/extra/report.md).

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
