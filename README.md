# Model writing benchmark: windshells

Which is the cheapest model that writes as well as the best one? A test of Anthropic, OpenAI, Google, DeepSeek and Qwen models writing about windshell jackets for four kinds of reader.

**Status: complete. Version 3 (`v3`) ran on 23 December 2026 for $375.34, including the reviews and pilot. An extra test took the total to $428.63.**

## Result

- **Highest score:** Claude Sonnet 5.6 at high, 95.0 out of 100, about 4.4 cents a piece. Claude Opus 5.6 at high (94.5) is too close to separate from it.
- **Cheapest as good:** GPT-6.2 Sol at low, 93.4, about 0.65 cents a piece.
- **Official result, from the finalists only:** GPT-6.3 Astra at low scored highest (94.1), but only with both Claude setups at high left out. The selection rule kept them out of the finals, so they ran afterwards on the same prompts, after the results had been seen. GPT-6.1 Terra at low was the official cheapest within the margins (89.7, about 0.35 cents). See [the extra report](results/extra/report.md).

### Leaderboard: every setup that ran on the 144 finals prompts

| Setup | Score out of 100 | Cents a piece | Note |
|---|---|---|---|
| Claude Sonnet 5.6, high | 95.0 | 4.39 | Highest score. Added after the official finals |
| Claude Opus 5.6, high | 94.5 | 6.49 | Added after the official finals |
| GPT-6.3 Astra, low | 94.1 | 2.58 | Official winner |
| GPT-6.2 Sol, low | 93.4 | 0.65 | Cheapest as good, with every setup counted |
| Claude Sonnet 5.6, medium | 93.3 | 1.73 | |
| Claude Opus 5.6, low | 92.7 | 2.87 | |
| GPT-6.1 Terra, low | 89.7 | 0.35 | Official cheapest as good |
| Gemini 4 Neon, low | 87.1 | 6.32 | |
| Qwen3.8, low | 85.6 | 5.87 | |
| DeepSeek V4.1 Flash, low | 85.3 | 0.34 | |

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
