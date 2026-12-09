# How I used AI

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

- **Discover & Define:** the label set is the standard 8 Lean wastes plus Value-adding. Claude drafted five invented process maps (57 steps); the answer key marks a defensible second label where Lean practitioners could disagree. Held-out maps were written before the first prompt ran.
- **Develop:** forced tool call for structured labels. One v2 run returned the steps as malformed JSON text, so the call now retries once on a malformed response.
- **Measure:** v1 matched 34/37 labels, but never used "low" confidence and gave one wrong label "high".
- **Iterate:** v2 asked for a runner-up label and defined confidence by how plausible the runner-up is, plus the textbook confusable pairs. Accuracy rose to 36/37 (held-out 19/20 → 20/20), but calibration didn't improve: v2 still never used "low", and its one miss was "high".
- **Override:** I didn't claim the calibration fix worked. The case study reports it as an open problem.
