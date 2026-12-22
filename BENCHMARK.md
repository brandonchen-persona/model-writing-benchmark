# Benchmark protocol

The models have reviewed the materials. No benchmark piece has been written yet. This file and everything it links to is tagged v1 before any benchmark writing.

## Question

What is the cheapest model and reasoning level that writes about windshell jackets as well as the best one? Which is the best model and reasoning level within each company? Where does paying more stop helping?

## Models and reasoning

13 models from five companies, all called through one model gateway. IDs, levels and prices are in `config/models.yaml`.

- Reasoning levels are low, medium and high. DeepSeek V4.1 Flash has no medium. Qwen3.8 2.4T has no high, so it runs low, medium and xhigh. That makes 38 configurations.
- Extra high is added for up to 3 models, only where high beats medium in the screen by more than the agreed quality margin of 0.21 and the 95% interval excludes zero. It runs the same screen prompts.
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
- Judges only: [scoring instructions](judge/score.md), [pair instructions](judge/pair.md), [fact sheet](judge/facts.md), [full intent](judge/intent.md)
- Criteria: [agreed](rubric/agreed.md), [source notes](rubric/sources.md), [seed criteria](rubric/draft-v0.md)
- Review record: every model's answers are under `reviews/results/`, and `scripts/run.py` is what sent them

## How the models agree the test

The assistant running the benchmark, a Claude model, drafts and merges. Each company has one vote. The repo owner approves the result before it is frozen.

1. **Draft.** The files above are the drafts. Plain sentences, no prompt habits specific to one company, the same text for every model.
2. **Propose criteria.** All 13 models, at their default reasoning level for this and the next two steps, propose scoring criteria on their own, from the source notes. They do not see the seed criteria. [Instructions](reviews/instructions/1-propose-criteria.md). Proposals are merged with model names removed. The seed criteria get no vote and are only used to check that nothing required is missing.
3. **Vote.** All 13 models vote on the criteria and their weights, the split between quality and rules, and how close counts as just as good. [Instructions](reviews/instructions/2-vote-criteria.md). A company keeps or drops a criterion by majority of its models, counting a proposed wording change as keep, with its tiebreak model deciding an even split. A criterion stays when 3 of 5 companies keep it. For every number (weights, split, margins), a company's answer is the average of its models and the final answer is the average of the five companies. The result is in [reviews/criteria-votes.md](reviews/criteria-votes.md).
4. **Review the materials.** First the agreed criteria are added to the end of each B3 brief. All 13 models then review the briefs, style guides, formats, fact sheet and the judges' description of each reader. [Instructions](reviews/instructions/3-review-materials.md). Suggestions are merged and put to one vote, which also covers the wording of the agreed criteria. Suggestions left off the vote are listed with the reason in [reviews/left-out.md](reviews/left-out.md). A change goes in when 3 of 5 companies back it. The [vote on the changes](reviews/change-votes.md) is recorded, and the wording in use is in [rubric/agreed.md](rubric/agreed.md).
5. **Read-back test.** All 13 models, each at its lowest reasoning level, say what each brief asks for and mark which rules sample sentences break, without writing any piece. [Instructions](reviews/instructions/4-read-back.md). Items and answers are in `reviews/readback-items.yaml`. A rule is reworded if any model gets either of its two sentences wrong. A B2 or B3 brief is reworded if any model misses the intended reader, and a B3 brief also if any model misses a required point. Up to 3 rounds. Anything still failing goes to the owner. [Result](reviews/readback-result.md).
6. **One more criterion.** The owner asked the models whether to score formulaic writing. It passed with 3 of 5 companies, and they chose its wording. [Vote](reviews/formula-vote.md).
7. **Approve and freeze.** The owner approves and the commit is tagged v1. A later edit means a new tag and a rerun of what it touched.

## Run order

1. **Pilot, 114 pieces.** All 38 configurations on 3 cells that are in neither the screen nor the finals, judged by 3 judges each, with 12 shared pieces, 6 damaged copies and 3 repeats for every judge. Run by `scripts/pilot.py`. Checks that the gateway passes prompts through unchanged, honors reasoning levels, answers with the model asked for, reports token counts and cuts off no input. Measures real cost, score spread and judge agreement, and whether judges can tell the three tones apart.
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

**Code checks.** Format (words, paragraphs, sentences, no headings or lists, nothing but the piece) and every hard rule in `harnesses/rules.yaml`. Code also flags possible breaks of default rules for judges to decide. Judges check what code cannot: the judgment rules and what each paragraph covers. A judged check is broken when at least 2 of the 3 judges say so.

A word is a space-separated run containing a letter or digit. A sentence ends at a full stop, exclamation mark or question mark followed by a space or the end of a paragraph, with common abbreviations excluded. Paragraphs are separated by blank lines. The checker is tested on labelled samples before it scores anything.

**Judges.** All 13 models judge, each at low reasoning.

- Each piece is scored by 3 judges from 3 different companies, never the company that wrote it. Assignments rotate so every configuration meets every judge about equally often.
- All 13 also score one shared set of 150 pieces. A judge's strictness is its average gap from the other judges on the pieces in that set that its company did not write, and its scores are shifted by that much.
- Judges do not see which model wrote a piece.
- The judge instructions were written after the criteria vote. The models did not review them, so the pilot checks that judges follow them.
- Each criterion gets 1 to 5, with a quoted line as evidence.
- Meeting the brief (C2) and serving the real reader (C4) are scored separately. C4 applies even when the brief never says who the reader is.
- Judges are not told the requested tone. They name the tone they hear and rate how well it lands. C5 is that rating, or 1 when the name does not match the request.
- The top 3 finalists are also compared in pairs on every finals prompt, in both orders, by a judge from neither writer's company. This checks the ranking and changes no score.

**Checking the judges.** Built into the shared set, with pass marks fixed before any results:

- **Planted faults.** 30 pieces get a copy that code has damaged: a false claim added, paragraphs shuffled, a brand name or jargon inserted. A judge must score the copy lower on the affected criterion at least 80% of the time.
- **Agreement.** A judge's scores must rank pieces roughly as the other judges do (rank correlation of 0.4 or more).
- **Consistency.** 20 pieces are scored twice.

A judge that fails is dropped and its pieces are rescored.

## Scoring and picking

- **Judged quality (Q):** the mean of the judge scores for each criterion, weighted by the agreed weights, on the 1 to 5 scale.
- **Rule compliance (R):** the share of applicable checks passed, one check per rule and per format line. Format checks apply to every piece. Style rules apply to H1 to H3.
- **Overall:** 70 x (Q - 1) / 4 plus 30 x R, out of 100. The 70 and 30 are what the models voted for.
- **Intervals:** 95% intervals come from resampling prompts, so both runs of a prompt stay together. Two setups are compared by their differences on the same prompts.
- **Winner:** highest overall in the finals. If the interval of its difference from the runner-up includes zero, it is a tie.
- **As good as the winner:** Q no more than 0.21 lower and R no more than 5.3 percentage points lower. Both must hold.
- **Value point:** the cheapest configuration that is as good as the winner.
- **Cost per usable piece:** price divided by the share that passes every hard check and is judged at least 4.

Style guides are compared on the 6 rules that H1, H2 and H3 share, with H0 as the baseline. Quality is only compared within the same length. Results are also shown by reader, length, tone, brief level, style guide and single rule.

## Tokens and cost

Estimates at public list prices. The pilot replaces them with measured token counts. The gateway lists no price for Qwen3.8 2.4T, so its public provider price is used. Gemini 3.8 Flash rises to $1.50 input and $7.50 output on 1 January 2027, and value rankings use that price.

| Work | Input tokens | Output tokens (including reasoning) | Cost |
|---|---|---|---|
| Writing, 4,800 pieces | about 3.4 million | about 12 million | about $120 |
| Judging, about 14,400 scores | about 50 million | about 14 million | about $215 |
| Shared judge set, about 1,950 scores | about 7 million | about 2 million | about $36 |
| Pair comparisons, about 900 calls | about 4 million | under 1 million | about $15 |
| Pilot, proposals, votes and reviews | under 2 million | under 1 million | about $20 |
| **Total** | **about 66 million** | **about 30 million** | **about $405** |

The optional extra-high stage is not in the table and adds up to about $75. If reasoning uses 2.5 times more tokens than assumed, the total is about $700, and the run stops at $500 to ask. These are list prices. A real bill can be lower with volume discounts or prompt caching.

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
