# Results

## Best overall

Every setup that ran on the finals prompts. Claude Sonnet 5.6 and Opus 5.6 at high had the highest first-round scores, but the selection rule left them out of the finals. They ran on the same prompts afterwards, at the owner's request.

- Highest score: **claude-sonnet-5-6 high (extra)**, tied with claude-opus-5-6 high (extra): the gap is too small to tell apart.
- As good as it: claude-sonnet-5-6 high (extra), claude-opus-5-6 high (extra), gpt-6.3-astra low, gpt-6.2-sol low, claude-sonnet-5-6 medium.
- Cheapest that is as good: **gpt-6.2-sol low**, $0.0065 a piece.

## Official result

As the protocol set it, from the finalists only. Claude Sonnet 5.6 and Opus 5.6 at high are not in this list, so gpt-6.3-astra low tops it only with those two left out.

- Highest score: **gpt-6.3-astra low**.
- As good as it: gpt-6.3-astra low, gpt-6.2-sol low, claude-sonnet-5-6 medium, gpt-6.1-terra low.
- Cheapest that is as good: **gpt-6.1-terra low**, $0.0035 a piece.

## Leaderboard: all 10 setups

| Setup | Overall | Quality | Rules passed | Gap to gpt-6.3-astra low (95%) | Cost a piece | Cost per usable piece |
|---|---|---|---|---|---|---|
| claude-sonnet-5-6 high (extra) | 95.0 | 4.73 | 99% | +0.9 (+0.3 to +1.4) | $0.0439 | $0.0468 |
| claude-opus-5-6 high (extra) | 94.5 | 4.74 | 97% | +0.4 (-0.2 to +0.9) | $0.0649 | $0.0866 |
| gpt-6.3-astra low | 94.1 | 4.67 | 99% | +0.0 (+0.0 to +0.0) | $0.0258 | $0.0277 |
| gpt-6.2-sol low | 93.4 | 4.65 | 98% | -0.7 (-1.3 to -0.1) | $0.0065 | $0.0078 |
| claude-sonnet-5-6 medium | 93.3 | 4.71 | 95% | -0.8 (-1.8 to +0.1) | $0.0173 | $0.0269 |
| claude-opus-5-6 low | 92.7 | 4.73 | 92% | -1.4 (-1.9 to -0.8) | $0.0287 | $0.1878 |
| gpt-6.1-terra low | 89.7 | 4.50 | 95% | -4.5 (-5.0 to -3.9) | $0.0035 | $0.0060 |
| gemini-4-neon low | 87.1 | 4.33 | 96% | -7.1 (-7.7 to -6.4) | $0.0632 | $0.0655 |
| qwen3p8-2p4t-a95b low | 85.6 | 4.25 | 96% | -8.5 (-9.3 to -7.7) | $0.0587 | $0.0671 |
| deepseek-v4p1-flash-1214 low | 85.3 | 4.25 | 95% | -8.8 (-9.5 to -8.0) | $0.0034 | $0.0042 |

## Every model

Each model's best reasoning level in the first round (48 prompts), and every level of it that ran on the finals prompts (144). Scores are out of 100.

| Model | Best level, first round | First-round score | Cost a piece | Finals score |
|---|---|---|---|---|
| claude-sonnet-5-6 | high | 95.5 | $0.0439 | medium: 93.3, high: 95.0 (extra) |
| claude-opus-5-6 | high | 94.9 | $0.0642 | low: 92.7, high: 94.5 (extra) |
| gpt-6.3-astra | medium | 94.3 | $0.0294 | low: 94.1 |
| gpt-6.2-sol | high | 93.9 | $0.0210 | low: 93.4 |
| gpt-6.1-terra | medium | 91.0 | $0.0057 | low: 89.7 |
| gemini-helium | high | 88.7 | $0.0779 | not run |
| gemini-4-neon | high | 88.4 | $0.1465 | low: 87.1 |
| gpt-6-luna | medium | 87.4 | $0.0013 | not run |
| gemini-4-argon | high | 87.1 | $0.1836 | not run |
| deepseek-v4p1-flash-1214 | high | 86.6 | $0.0045 | low: 85.3 |
| qwen3p8-2p4t-a95b | medium | 86.2 | $0.0563 | low: 85.6 |
| claude-haiku-5-5 | high | 84.5 | $0.0070 | not run |
| gemini-3.8-flash | medium | 81.7 | $0.0538 | not run |

## Within each company (first round)

Every model and reasoning level. A tie means the 95% interval of the gap to the company's best includes zero.

### Anthropic

Best: claude-sonnet-5-6 high. Cheapest tied with it: claude-sonnet-5-6 high.

| Setup | Overall | Quality | Rules passed | Cost a piece | Tied with best | Finals score |
|---|---|---|---|---|---|---|
| claude-sonnet-5-6 high | 95.5 | 4.76 | 99% | $0.0439 | yes | 95.0 (extra) |
| claude-opus-5-6 high | 94.9 | 4.75 | 98% | $0.0642 | yes | 94.5 (extra) |
| claude-opus-5-6 low | 93.5 | 4.76 | 93% | $0.0289 | no | 92.7 |
| claude-sonnet-5-6 low | 93.4 | 4.74 | 93% | $0.0143 | no | not run |
| claude-opus-5-6 medium | 93.3 | 4.73 | 93% | $0.0379 | no | not run |
| claude-sonnet-5-6 medium | 92.8 | 4.67 | 95% | $0.0173 | no | 93.3 |
| claude-haiku-5-5 high | 84.5 | 4.19 | 96% | $0.0070 | no | not run |
| claude-haiku-5-5 medium | 82.0 | 4.09 | 93% | $0.0030 | no | not run |
| claude-haiku-5-5 low | 80.0 | 4.06 | 88% | $0.0018 | no | not run |

### OpenAI

Best: gpt-6.3-astra medium. Cheapest tied with it: gpt-6.2-sol low.

| Setup | Overall | Quality | Rules passed | Cost a piece | Tied with best | Finals score |
|---|---|---|---|---|---|---|
| gpt-6.3-astra medium | 94.3 | 4.68 | 100% | $0.0294 | yes | not run |
| gpt-6.3-astra high | 94.2 | 4.68 | 100% | $0.0601 | yes | not run |
| gpt-6.3-astra low | 94.1 | 4.67 | 99% | $0.0258 | yes | 94.1 |
| gpt-6.2-sol high | 93.9 | 4.65 | 100% | $0.0210 | yes | not run |
| gpt-6.2-sol low | 93.6 | 4.66 | 99% | $0.0065 | yes | 93.4 |
| gpt-6.2-sol medium | 93.4 | 4.64 | 99% | $0.0074 | no | not run |
| gpt-6.1-terra medium | 91.0 | 4.54 | 97% | $0.0057 | no | not run |
| gpt-6.1-terra high | 90.5 | 4.50 | 97% | $0.0103 | no | not run |
| gpt-6.1-terra low | 89.6 | 4.50 | 94% | $0.0035 | no | 89.7 |
| gpt-6-luna medium | 87.4 | 4.40 | 93% | $0.0013 | no | not run |
| gpt-6-luna low | 87.1 | 4.40 | 92% | $0.0006 | no | not run |
| gpt-6-luna high | 86.7 | 4.34 | 94% | $0.0018 | no | not run |

### Google

Best: gemini-helium high. Cheapest tied with it: gemini-helium high.

| Setup | Overall | Quality | Rules passed | Cost a piece | Tied with best | Finals score |
|---|---|---|---|---|---|---|
| gemini-helium high | 88.7 | 4.39 | 98% | $0.0779 | yes | not run |
| gemini-4-neon high | 88.4 | 4.37 | 98% | $0.1465 | yes | not run |
| gemini-4-neon medium | 87.6 | 4.34 | 97% | $0.1056 | yes | not run |
| gemini-4-neon low | 87.4 | 4.35 | 96% | $0.0606 | no | 87.1 |
| gemini-helium medium | 87.3 | 4.33 | 97% | $0.0402 | no | not run |
| gemini-4-argon high | 87.1 | 4.30 | 98% | $0.1836 | no | not run |
| gemini-helium low | 86.5 | 4.30 | 96% | $0.0224 | no | not run |
| gemini-4-argon low | 83.4 | 4.26 | 88% | $0.0152 | no | not run |
| gemini-4-argon medium | 82.8 | 4.22 | 89% | $0.0152 | no | not run |
| gemini-3.8-flash medium | 81.7 | 4.04 | 95% | $0.0538 | no | not run |
| gemini-3.8-flash high | 80.4 | 3.96 | 95% | $0.0804 | no | not run |
| gemini-3.8-flash low | 79.0 | 3.96 | 91% | $0.0096 | no | not run |

### DeepSeek

Best: deepseek-v4p1-flash-1214 high. Cheapest tied with it: deepseek-v4p1-flash-1214 low.

| Setup | Overall | Quality | Rules passed | Cost a piece | Tied with best | Finals score |
|---|---|---|---|---|---|---|
| deepseek-v4p1-flash-1214 high | 86.6 | 4.30 | 96% | $0.0045 | yes | not run |
| deepseek-v4p1-flash-1214 low | 85.8 | 4.26 | 96% | $0.0035 | yes | 85.3 |

### Qwen

Best: qwen3p8-2p4t-a95b medium. Cheapest tied with it: qwen3p8-2p4t-a95b low.

| Setup | Overall | Quality | Rules passed | Cost a piece | Tied with best | Finals score |
|---|---|---|---|---|---|---|
| qwen3p8-2p4t-a95b medium | 86.2 | 4.29 | 95% | $0.0563 | yes | not run |
| qwen3p8-2p4t-a95b low | 85.8 | 4.27 | 95% | $0.0551 | yes | 85.6 |
| qwen3p8-2p4t-a95b xhigh | 85.4 | 4.24 | 96% | $0.0584 | yes | not run |

## Style guides (first round)

The six rules that H1, H2 and H3 share. H0 was given no rules.

| Style guide | Shared rules followed | Quality short | Quality medium | Quality long |
|---|---|---|---|---|
| H0 | 84% | 4.23 | 4.43 | 4.41 |
| H1 | 93% | 4.37 | 4.55 | 4.38 |
| H2 | 94% | 4.39 | 4.54 | 4.38 |
| H3 | 94% | 4.41 | 4.41 | 4.44 |

## By reader (first round)

| Reader | Quality | Rules passed |
|---|---|---|
| bike-commute | 4.33 | 96% |
| trail-running | 4.45 | 95% |
| ultralight-hiking | 4.40 | 95% |
| urban-running | 4.46 | 96% |

## By length (first round)

| Length | Quality | Rules passed |
|---|---|---|
| long | 4.40 | 93% |
| medium | 4.48 | 96% |
| short | 4.35 | 97% |

## By tone (first round)

| Tone | Quality | Rules passed |
|---|---|---|
| funny | 4.40 | 96% |
| thoughtful | 4.42 | 95% |

## By brief level (first round)

| Brief level | Quality | Rules passed |
|---|---|---|
| b1 | 4.35 | 94% |
| b2 | 4.41 | 96% |
| b3 | 4.48 | 96% |

- thoughtful asked: judges heard it in 85% of answers.
- funny asked: judges heard it in 85% of answers.

## Single rules (first round)

Share of pieces that followed each.

R01 100%, R02 100%, R03 94%, R04 71%, R05 100%, R06 99%, R07 100%, R08 99%, R09 98%, R10 100%, R11 100%, R12 96%, R13 99%, R14 100%, R15 99%, R16 99%, R17 66%, R18 78%, format only 100%, format plain 100%, format shape 98%, format words 81%.

## Head to head

Each prompt judged in both orders by a judge from neither company. A check on the ranking; it changes no score. The extra stopped at its spending limit after 1,011 of 1,152 comparisons; the 890 with both orders are counted.

- claude-sonnet-5-6 medium won 151, gpt-6.2-sol low won 137, same 0. The piece shown first won 45%.
- claude-sonnet-5-6 medium won 159, gpt-6.3-astra low won 129, same 0. The piece shown first won 47%.
- gpt-6.2-sol low won 147, gpt-6.3-astra low won 140, same 1. The piece shown first won 43%.
- claude-opus-5-6 high (extra) won 166, gpt-6.2-sol low won 61, same 1. The piece shown first won 52%.
- claude-opus-5-6 high (extra) won 185, gpt-6.3-astra low won 45, same 0. The piece shown first won 49%.
- claude-sonnet-5-6 high (extra) won 132, gpt-6.2-sol low won 83, same 1. The piece shown first won 48%.
- claude-sonnet-5-6 high (extra) won 144, gpt-6.3-astra low won 71, same 1. The piece shown first won 51%.

## Judges

| Judge | Strictness | Agreement | Faults caught | Repeat gap | Used |
|---|---|---|---|---|---|
| claude-haiku-5-5 | -0.52 | 0.60 | 25 of 30 | 0.20 | yes |
| claude-sonnet-5-6 | -0.51 | 0.85 | 28 of 30 | 0.09 | yes |
| claude-opus-5-6 | -0.42 | 0.90 | 30 of 30 | 0.04 | yes |
| gpt-6-luna | -0.26 | 0.78 | 28 of 30 | 0.17 | yes |
| gpt-6.1-terra | -0.00 | 0.87 | 29 of 30 | 0.10 | yes |
| gpt-6.2-sol | -0.11 | 0.87 | 22 of 28 | 0.08 | no |
| gpt-6.3-astra | -0.39 | 0.89 | 21 of 30 | 0.09 | no |
| gemini-3.8-flash | 0.39 | 0.25 | 30 of 30 | 0.04 | no |
| gemini-helium | 0.16 | 0.68 | 29 of 30 | 0.13 | yes |
| gemini-4-neon | 0.20 | 0.72 | 30 of 30 | 0.04 | yes |
| gemini-4-argon | 0.19 | 0.73 | 27 of 30 | 0.11 | yes |
| deepseek-v4p1-flash-1214 | 0.26 | 0.72 | 29 of 30 | 0.17 | yes |
| qwen3p8-2p4t-a95b | 0.24 | 0.74 | 29 of 30 | 0.13 | yes |

## The run

- 17,081 answers kept, 2,163 of them from the extra. Answered by a different model than asked: 0. Stopped before finishing: 0.
- First-round pieces with a score: 1,824. Finals: 1,152. Extra: 288.
- Spent in all, with the reviews and pilot: $428.63 of $500, of which the extra was $53.29.
- Every piece and judge answer is in the `.jsonl` files here and in `../extra/`.
