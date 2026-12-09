# How I used AI

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

## Waste labels (v1 → v2)
- Claude drafted five invented process maps (57 steps); the answer key marks a defensible second label where Lean practitioners could disagree. Held-out maps were written before the first prompt ran.
- v1 matched 34/37 labels but never used "low" confidence and gave one wrong label "high". v2 added a runner-up label and defined confidence by the runner-up: 36/37 (held-out 19/20 → 20/20), but calibration didn't improve. Reported as open.
- Repeat runs (3 each) later showed the 34 → 36 "gain" was run-to-run variation: v1 averages 34.3 and v2 34.7 on the original maps, and 19.7 vs 18.7 held-out. v2 stays for the runner-up label, not accuracy.

## From classifier to analyzer (v3)
- Discovery input (my own practice, and the Lean6 Studio demo I built earlier): a waste label is a diagnosis, but a Kaizen team needs the future state. Scope added: paste or upload (text, Word, PDF, picture), current-state flow, waste overlay, proposed future state with accept/reject.
- First pipeline run: the guardrails passed every input, but reading the outputs showed what they missed: extraction turned a 12-step list into 17 steps (inventing a check), "automate" changes came with no new wording, and new steps duplicated changed steps. I added three checks; v1 then passed 1 of 7 inputs.
- Prompt-only fix (v2) didn't hold: the model still reordered steps "logically". v3 moved the job to code: a pasted list keeps its exact text and order, and the model only adds roles. Extraction became exact on 5 of 5 text maps; 5 of 7 inputs pass every check, and the other 2 are flagged to the expert.
- Lesson: let code do what code can guarantee, and use the model where judgment is needed.
