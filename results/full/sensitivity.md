# How firm is the finals ranking

Overall score of each finalist when one scoring choice is changed, with the two extra setups that were run after the results. Made by `scripts/sensitivity.py` from the saved answers.

| Setup | As run | No cap at 5 after the strictness shift | No strictness shift | Only Google, DeepSeek and Qwen judges | Quality only, as run |
|---|---|---|---|---|---|
| claude-sonnet-5-6 high (extra) | 95.0 | 95.1 | 97.0 | 94.3 | 4.73 |
| claude-opus-5-6 high (extra) | 94.5 | 94.5 | 96.5 | 94.2 | 4.74 |
| gpt-6.3-astra low | 94.1 | 94.3 | 93.3 | 93.2 | 4.67 |
| gpt-6.2-sol low | 93.4 | 93.5 | 92.5 | 92.4 | 4.65 |
| claude-sonnet-5-6 medium | 93.3 | 93.4 | 94.7 | 92.5 | 4.71 |
| claude-opus-5-6 low | 92.7 | 92.8 | 94.2 | 92.5 | 4.73 |
| gpt-6.1-terra low | 89.7 | 89.7 | 88.6 | 89.0 | 4.50 |
| gemini-4-neon low | 87.1 | 87.1 | 83.1 | 87.7 | 4.33 |
| qwen3p8-2p4t-a95b low | 85.6 | 85.6 | 83.3 | 86.7 | 4.25 |
| deepseek-v4p1-flash-1214 low | 85.3 | 85.3 | 82.6 | 84.7 | 4.25 |

## What holds back each finalist

Share of finals pieces. A piece is usable when it keeps every format line and every rule code can read, and scores at least 4.

| Setup | Usable | Word count right | Shape right | Code-read rules all kept | Scored 4 or more |
|---|---|---|---|---|---|
| claude-sonnet-5-6 high (extra) | 94% | 94% | 98% | 99% | 100% |
| claude-opus-5-6 high (extra) | 75% | 76% | 99% | 99% | 100% |
| gpt-6.3-astra low | 93% | 94% | 100% | 100% | 99% |
| gpt-6.2-sol low | 83% | 84% | 99% | 100% | 100% |
| claude-sonnet-5-6 medium | 65% | 65% | 93% | 97% | 98% |
| claude-opus-5-6 low | 15% | 17% | 97% | 98% | 100% |
| gpt-6.1-terra low | 58% | 58% | 100% | 99% | 99% |
| gemini-4-neon low | 97% | 100% | 100% | 100% | 97% |
| qwen3p8-2p4t-a95b low | 88% | 100% | 100% | 100% | 88% |
| deepseek-v4p1-flash-1214 low | 81% | 97% | 100% | 100% | 84% |

## Screen leaders that did not reach the finals

Each model entered the finals at one level, the cheapest within the margins of its best. That left out the two highest screen scores, which the extra then ran on the finals prompts (tables above). Gaps here are on the same 48 screen prompts.

- claude-sonnet-5-6 high minus gpt-6.3-astra low: +1.4 points (95% +0.7 to +2.2).
- claude-sonnet-5-6 high minus gpt-6.2-sol low: +1.9 points (95% +0.9 to +2.9).
- claude-opus-5-6 high minus gpt-6.3-astra low: +0.8 points (95% +0.1 to +1.6).
- claude-opus-5-6 high minus gpt-6.2-sol low: +1.3 points (95% +0.4 to +2.2).

## Who preferred Claude Sonnet in pairs

Share of each judge's comparisons that Sonnet 5.6 medium won against the two OpenAI finalists.

- gemini-helium: 63% of 114.
- gemini-4-neon: 60% of 116.
- gemini-4-argon: 50% of 116.
- deepseek-v4p1-flash-1214: 43% of 116.
- qwen3p8-2p4t-a95b: 53% of 114.
