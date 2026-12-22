# Benchmark protocol

Draft 1. Nothing has been run. This file and everything it links to is tagged v1 before any benchmark writing.

## Question

What is the cheapest model and reasoning level that writes about windshell jackets as well as the best one? Which is the best model and reasoning level within each company? Where does paying more stop helping?

## Models and reasoning

13 models from five companies, all called through one model gateway. IDs, levels and prices are in `config/models.yaml`.

- Reasoning levels are low, medium and high. DeepSeek V4.1 Flash has no medium. Qwen3.8 2.4T has no high, so it runs low, medium and xhigh. That makes 38 configurations.
- Extra high is added for up to 3 models, only where high beats medium in the screen by more than the agreed margin and the 95% interval excludes zero.
- Level names do not mean equal thinking across companies. Compare quality and cost, not labels.
- Every call uses default sampling, no tools, a fresh conversation and a generous output limit.

## What varies

| Part | Levels |
|---|---|
| Reader | city runner, trail running club member, office bike commuter, ultralight hiker |
| Brief | B1 topic only, B2 adds context that implies the reader, B3 adds success criteria |
| Style guide | H0 none, H1 6 rules, H2 18 rules, H3 the same 18 rules with examples |
| Length | short, medium, long |
| Tone | thoughtful, funny, somber |

A cell is one brief level, style guide, length and tone: 3 x 4 x 3 x 3 = 108 cells. Each cell is written for all 4 readers, giving 432 exact prompts.

### How one call is put together

- System message: the style guide file, word for word. H0 sends no system message.
- User message, in this order with a blank line between: the brief, the length format, the tone line.

Nothing else is added. Files that get sent hold only the text to send.

## Files

- City running: [B1](briefs/urban-running/b1.md), [B2](briefs/urban-running/b2.md), [B3](briefs/urban-running/b3.md)
- Trail running: [B1](briefs/trail-running/b1.md), [B2](briefs/trail-running/b2.md), [B3](briefs/trail-running/b3.md)
- Bike commute: [B1](briefs/bike-commute/b1.md), [B2](briefs/bike-commute/b2.md), [B3](briefs/bike-commute/b3.md)
- Ultralight hiking: [B1](briefs/ultralight-hiking/b1.md), [B2](briefs/ultralight-hiking/b2.md), [B3](briefs/ultralight-hiking/b3.md)
- Style guides: [H1](harnesses/h1.md), [H2](harnesses/h2.md), [H3](harnesses/h3.md). Rule list and checks: `harnesses/rules.yaml`
- Lengths: [short](prompts/length-short.md), [medium](prompts/length-medium.md), [long](prompts/length-long.md)
- Tones: [thoughtful](prompts/tone-thoughtful.md), [funny](prompts/tone-funny.md), [somber](prompts/tone-somber.md)
- Judges only: [fact sheet](judge/facts.md), [full intent](judge/intent.md)
- Criteria: [source notes](rubric/sources.md), [seed criteria](rubric/draft-v0.md)

## How the models agree the test

The assistant running the benchmark, a Claude model, drafts and merges. Each company has one vote. The repo owner approves the result before it is frozen.

1. **Draft.** The files above are the drafts. Plain sentences, no prompt habits specific to one company, the same text for every model.
2. **Propose criteria.** All 13 models propose scoring criteria on their own, from the source notes. They do not see the seed criteria. [Instructions](reviews/instructions/1-propose-criteria.md). Proposals are merged with model names removed. The seed criteria get no vote and are only used to check that nothing required is missing.
3. **Vote.** All 13 models vote on the criteria and their weights, the split between quality and rules, and how close counts as just as good. [Instructions](reviews/instructions/2-vote-criteria.md). A company keeps or drops a criterion by majority of its models, with its tiebreak model deciding an even split. A criterion stays when 3 of 5 companies keep it. For every number (weights, split, margins), a company's answer is the average of its models and the final answer is the average of the five companies.
4. **Review the materials.** First the B3 success criteria are rewritten to match the agreed rubric. All 13 models then review the briefs, style guides, formats, fact sheet and the judges' description of each reader. [Instructions](reviews/instructions/3-review-materials.md). Suggestions are merged and put to one vote. A change goes in when 3 of 5 companies back it.
5. **Read-back test.** All 13 models say what each brief asks for and mark which rules sample sentences break, without writing any piece. [Instructions](reviews/instructions/4-read-back.md). Items and answers are in `reviews/readback-items.yaml`. A rule is reworded if any model gets either of its two sentences wrong. A B2 or B3 brief is reworded if any model misses the intended reader, and a B3 brief also if any model misses a required point. Up to 3 rounds. Anything still failing goes to the owner.
6. **Approve and freeze.** The owner approves and the commit is tagged v1. A later edit means a new tag and a rerun of what it touched.

## Run order

1. **Pilot, about 100 pieces.** Checks that the gateway passes prompts through unchanged, honors reasoning levels, answers with the model asked for, reports token counts and cuts off no input. Measures real cost, score spread and judge agreement, and whether judges can tell the three tones apart.
2. **Screen, 3,648 pieces.** All 38 configurations on the 12 balanced cells in `config/screen-cells.yaml`, for all 4 readers, twice. The first pass finishes before the second starts, so a full comparison exists even if the run stops early.
3. **Finals, 1,152 pieces.** The best configuration from each company plus 3 value picks, on the 36 further cells in `config/finals-cells.yaml` and all 4 readers. With the screen that covers 48 of the 108 cells; the rest are not run. Each model enters at one reasoning level, the cheapest within the agreed margin of its best.
4. **Write-up.**

Once started, the run needs no one watching it. Each stage starts when the one before it finishes, finals included, and the projected total is logged first. It stops and sends a message only if the total would pass $500, a spending limit refuses the calls, or a pilot check fails.

## How many runs

Every configuration runs each screen prompt twice: 96 pieces per configuration. The second run shows how consistent a configuration is, not only how good it is on average. Finalists reach 240 pieces each.

| Pieces per configuration | Rule pass rate known to about | Smallest quality gap reliably visible (1 to 5) |
|---|---|---|
| 96 (screen) | ±8 points | 0.2 |
| 240 (finalists) | ±5 points | 0.12 |

Rough figures assuming an 80% pass rate and a spread of 0.6 in paired score differences. Two runs of one prompt are alike, so they count for less than two different prompts. The pilot replaces these guesses.

Within each company, every model and reasoning level is ranked on the same prompts. Two that are closer than the test can see are reported as a tie, and the cheaper one is named.

## Checking and judging

Everything is automated. No person scores any piece.

**Code checks.** Format (words, paragraphs, sentences, no headings or lists) and every hard rule in `harnesses/rules.yaml`. Code also flags possible breaks of default rules for judges to decide.

A word is a space-separated run containing a letter or digit. A sentence ends at a full stop, exclamation mark or question mark followed by a space or the end of a paragraph, with common abbreviations excluded. Paragraphs are separated by blank lines. The checker is tested on labelled samples before it scores anything.

**Judges.** All 13 models judge, each at low reasoning.

- Each piece is scored by 3 judges from 3 different companies, never the company that wrote it. Assignments rotate so every configuration meets every judge about equally often.
- All 13 also score one shared set of 150 pieces. It shows how strict each judge is, and its scores are adjusted for that.
- Judges do not see which model wrote a piece.
- Each criterion gets 1 to 5, with a quoted line as evidence.
- "Met the brief as written" and "served the reader's full need" are scored separately. The second applies even when the brief never says who the reader is.
- Judges are not told the requested tone. They name the tone they hear and rate how well it lands, and code compares the name with the request.
- Finalists are also compared in pairs, shown in both orders.

Judge prompts are written after the criteria vote and frozen with everything else.

**Checking the judges.** Built into the shared set, with pass marks fixed before any results:

- **Planted faults.** 30 pieces get a copy that code has damaged: a false claim added, paragraphs shuffled, a brand name or jargon inserted. A judge must score the copy lower on the affected criterion at least 80% of the time.
- **Agreement.** A judge's scores must rank pieces roughly as the other judges do (rank correlation of 0.4 or more).
- **Consistency.** 20 pieces are scored twice.

A judge that fails is dropped and its pieces are rescored.

## Scoring and picking

- **Judged quality:** weighted mean of judge scores, 1 to 5.
- **Rule compliance:** share of applicable checks passed. Format checks apply to every piece. Style rules apply to H1 to H3.
- **Overall:** quality (rescaled to 0 to 1) and compliance, in the split the models vote for.
- **Winner:** highest overall in the finals. If its interval overlaps the runner-up's, it is a tie.
- **Value point:** the cheapest configuration that is within the voted margins of the winner.
- **Cost per usable piece:** price divided by the share that passes every hard check and is judged at least 4.

Style guides are compared on the 6 rules that H1, H2 and H3 share, with H0 as the baseline. Quality is only compared within the same length. Results are also shown by reader, length, tone, brief level, style guide and single rule.

## Tokens and cost

Estimates at public list prices. The pilot replaces them with measured token counts. The gateway lists no price for Qwen3.8 2.4T, so its public provider price is used. Gemini 3.8 Flash rises to $1.50 input and $7.50 output on 1 January 2027, and value rankings use that price.

| Work | Input tokens | Output tokens (including reasoning) | Cost |
|---|---|---|---|
| Writing, 4,800 pieces | about 3.4 million | about 12 million | about $120 |
| Judging, about 14,400 scores | about 50 million | about 14 million | about $215 |
| Shared judge set, about 1,950 scores | about 7 million | about 2 million | about $36 |
| Pilot, proposals, votes and reviews | under 2 million | under 1 million | about $20 |
| **Total** | **about 62 million** | **about 29 million** | **about $390** |

The optional extra-high stage is not in the table and adds up to about $75. If reasoning uses 2.5 times more tokens than assumed, the total is about $680, and the run stops at $500 to ask. These are list prices. A real bill can be lower with volume discounts or prompt caching.

## Running in batches

Each stage is sent in small batches. The runner reads its gateway model IDs, request rate, concurrency and daily spend limits from a local file that is not committed. It streams each call so long reasoning does not time out, saves every result as it arrives, skips finished work on restart, waits and retries when the gateway says to slow down, and stops at the daily or total limit.

## Fairness

- Every model gets the same text.
- The requested model ID and the model that answered are logged with every output.
- Each stage runs in as short a time window as the limits allow, with models interleaved.
- Refusals, cut-offs and errors are kept and counted. A network or rate-limit failure with no model output may be retried, and is logged.
- Outputs, judgments, token counts and costs are published under `results/`.
- Keys, tokens and internal addresses are never written to the repo.

## Limits

- Windshell writing only. Results may not carry over to other topics.
- No person scores anything, so the results show what AI judges rate highly, not what readers prefer. The judge checks catch careless judging, not a taste the judges share.
- One gateway only, so DeepSeek is tested with Flash and not Pro, and Qwen with the older Qwen3.8 2.4T and not Qwen4.
- The drafter is a Claude model. The vote and read-back test reduce that bias and do not remove it.
