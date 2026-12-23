# What the pilot showed

- **Gateway:** all 693 calls were answered by the model asked for, none was cut off, all reported token counts, and input sizes show no added prompt.
- **Reasoning levels:** most models used more reasoning tokens at higher levels. Exceptions, on 3 pieces each: Opus used fewer at medium than low, Qwen3.8 about the same at medium and xhigh, and Argon's low and medium looked alike.
- **Tone:** judges named funny (108 of 112) and thoughtful (106 of 114) correctly, but somber only 7 of 113. Defining the tones did not help (9 of 151). Rating the strength of each tone separates them a little: somber requests averaged 1.4 to 2.1 on somber, thoughtful requests 1.0 to 1.3.
- **Judges:** planted faults were mostly caught (false claim 25 of 26, jargon 26 of 26, shuffled 21 of 26). Astra caught 4 of 6, under the 80% mark. Agreement on the 12 shared pieces was under 0.4 for Gemini 3.8 Flash, DeepSeek and Haiku. That is too few pieces to drop a judge; the pass marks apply to the 150 shared pieces.
- **Cost:** the total in report.md is too low. With judges assigned as the protocol requires, the DeepSeek and Qwen judges score 2,016 pieces each and the full run comes to about $621. Without the Neon, Astra and Qwen judges, and letting two judges of a piece share a company, it is about $407. `python3 scripts/estimate.py`.
