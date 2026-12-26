# Vote on a score for formulaic writing

The question is in instructions/5-vote-formula.md. It passes when 3 of the 5 companies vote yes.

- Add it: 3 of 5 companies (Anthropic, Google, OpenAI), 9 of 13 models.
- Weight, averaged by company with a no counting as 0: 3.5.
- Line in the detailed briefs: 3 of 5 companies.
- Wording: the tighter version B was chosen by 5 of 5 companies and 11 of 13 models.

- claude-haiku-5-5: no, 0. Stock phrasing is already penalised through the style rules where a guide exists, and C4 and C5 already catch generic, unfitting writing, so C8 would mostly count the same patterns twice.
- claude-sonnet-5-6: yes, 8. Formulaic writing noticeably weakens a piece even when it is clear, accurate and on brief, and pieces written with no style guide currently have little to catch it, which outweighs some double counting at a modest weight.
- claude-opus-5-6: yes, 8. Stock phrasing is a real quality fault that C1 to C7 do not capture, and without this criterion it goes largely unscored in pieces written with no style guide, so a modest weight is worth some double counting.
- gpt-6-luna: yes, 8. Formulaic phrasing can make a piece feel generic even when it follows the style guide, so it deserves a distinct, modestly weighted score.
- gpt-6.1-terra: yes, 5. It captures formulaic writing even when no style guide applies, provided the score reflects the writing rather than rule violations.
- gpt-6.2-sol: yes, 5. A low-weight criterion captures when stock patterns make a piece feel interchangeable, even without a style guide, while limiting the effect of overlap with rule scoring.
- gpt-6.3-astra: yes, 6. Formulaic writing can diminish a reader’s experience even when it is clear, concise and well pitched, and pieces without a style guide should be judged on that quality too.
- gemini-3.8-flash: yes, 9.5. It captures a major quality failure mode of generic AI templates on briefs that lack style rules, without relying purely on mechanical rule checks.
- gemini-helium: yes, 8. Formulaic prose is a core quality flaw that goes unpenalized whenever there is no style guide, and a holistic check captures templated writing beyond what rule-based checks catch.
- gemini-4-neon: yes, 8. Formulaic prose is a major quality flaw that goes unmeasured on pieces without a style guide and can still slip past explicit rules, so a modest holistic criterion is worth the minor overlap.
- gemini-4-argon: no, 0. It double-counts against the style guide rules for styled pieces and heavily overlaps with C3, C4, and C7, which already penalize generic content and throat-clearing.
- deepseek-v4p1-flash-1214: no, 0. Stock phrasing is already handled by the separately scored style rules and, where it actually damages the piece, by C1, C4, C5 or C7, so C8 would double-count some pieces while judging others unevenly.
- qwen3p8-2p4t-a95b: no, 0. Formulaic phrasing is already handled by style-guide rules where they exist and by the existing audience, tone, economy, and real-reader criteria, so adding it would double-count without a clear gap.
