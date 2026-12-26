# Pilot report

- Pieces: 114 of 114. Judge answers: 579, 3 unreadable.
- Spent on the pilot: $16.91. Spent in all, with the reviews: $24.04.

## Gateway

- Answered by a different model than asked: 0 of 693 calls.
- Stopped before finishing: 0 calls.
- Calls without a token count: 0.
- Input tokens per 1,000 characters sent: 236 to 356, middle 262. Far from the middle: none.

## Reasoning levels

Mean reasoning tokens per piece, lowest level first.

- claude-haiku-5-5: low 1880, medium 8156, high 14248. rises with level.
- claude-sonnet-5-6: low 171, medium 674, high 3954. rises with level.
- claude-opus-5-6: low 883, medium 250, high 2884. does not rise steadily.
- gpt-6-luna: low 570, medium 1636, high 2412. rises with level.
- gpt-6.1-terra: low 33, medium 441, high 1379. rises with level.
- gpt-6.2-sol: low 0, medium 46, high 1394. rises with level.
- gpt-6.3-astra: low 3, medium 9, high 844. rises with level.
- gemini-3.8-flash: low n/a, medium 5155, high 10751. not reported.
- gemini-helium: low 2488, medium 4164, high 8956. rises with level.
- gemini-4-neon: low 3229, medium 6302, high 8696. rises with level.
- gemini-4-argon: low n/a, medium n/a, high 6897. not reported.
- deepseek-v4p1-flash-1214: low 5441, high 6593. rises with level.
- qwen3p8-2p4t-a95b: low 7628, medium 12936, xhigh 12611. does not rise steadily.

## Format and rules

- short: words right in 28 of 38, shape right in 38 of 38, plain right in 38 of 38, only right in 38 of 38.
- medium: words right in 36 of 38, shape right in 38 of 38, plain right in 38 of 38, only right in 38 of 38.
- long: words right in 34 of 38, shape right in 37 of 38, plain right in 38 of 38, only right in 38 of 38.
- Rules read by code, share followed: R01 100%, R02 100%, R07 99%, R08 100%, R09 99%, R10 100%.

## Scores

- Quality: mean 4.30 on 1 to 5, spread (standard deviation) 0.38.
- Setup averages run from 3.69 to 4.85 over 3 pieces each. Too few to rank.
- Rules passed: mean 96%.

## Tone

- funny asked: judges heard it 108 of 112 times. Otherwise thoughtful 4.
- somber asked: judges heard it 7 of 113 times. Otherwise thoughtful 98, none 8.
- thoughtful asked: judges heard it 106 of 114 times. Otherwise none 8.

## Judges

Strictness is the gap from the other judges. Agreement is the rank correlation with them (pass at 0.4). Faults caught is how often a damaged copy scored lower on the affected criterion (pass at 80%). Repeat gap is the change in quality on a second scoring.

| Judge | Strictness | Agreement | Faults caught | Repeat gap |
|---|---|---|---|---|
| claude-haiku-5-5 | -0.53 | 0.35 | 6 of 6 | 0.25 |
| claude-sonnet-5-6 | -0.77 | 0.82 | 5 of 6 | 0.06 |
| claude-opus-5-6 | -0.57 | 0.77 | 6 of 6 | 0.00 |
| gpt-6-luna | -0.21 | 0.68 | 6 of 6 | 0.29 |
| gpt-6.1-terra | -0.15 | 0.90 | 5 of 6 | 0.11 |
| gpt-6.2-sol | -0.08 | 0.85 | 5 of 6 | 0.10 |
| gpt-6.3-astra | -0.42 | 0.85 | 4 of 6 | 0.00 |
| gemini-3.8-flash | 0.39 | 0.07 | 6 of 6 | 0.05 |
| gemini-helium | 0.27 | 0.82 | 6 of 6 | 0.06 |
| gemini-4-neon | 0.25 | 0.62 | 6 of 6 | 0.14 |
| gemini-4-argon | 0.20 | 0.41 | 6 of 6 | 0.03 |
| deepseek-v4p1-flash-1214 | 0.31 | 0.34 | 5 of 6 | 0.04 |
| qwen3p8-2p4t-a95b | 0.26 | 0.81 | 6 of 6 | 0.06 |

- false-claim: caught 25 of 26 times.
- jargon: caught 26 of 26 times.
- shuffled: caught 21 of 26 times.

## Cost and time for the full run

- A piece costs $0.0343 and takes 33s on average.
- A judge answer costs $0.0223 and takes 16s on average.
- Screen and finals: writing about $165, judging and pairs about $400, total with what is spent about $589. The cap is $500. This counts every judge equally and so runs low: see scripts/estimate.py.
- 22,700 calls. About 25 hours at 5 at a time, 13 hours at 10.
