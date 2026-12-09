# Lean Waste Classifier

**A first-draft waste label for every process step, so the Kaizen session is spent on fixes, not labeling.**

| | |
| --- | --- |
| **Role** | Product manager (solo build with AI assistance) |
| **Timeline** | December 2026, about half a day |
| **AI technique** | LLM classification with human review |
| **Tools** | Claude Haiku 5.5, Python, Streamlit |
| **Links** | [Demo](https://lean-waste-classifier.streamlit.app/) · [PRD](prd.md) · [Code](https://github.com/tfmontague/lean-waste-classifier) |

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

## Summary

- **Problem:** in a Kaizen event, labeling each process step with its waste can take half the session, leaving less time for countermeasures.
- **Solution:** each step gets a label (one of the 8 Lean wastes or Value-adding), a runner-up, a confidence, a rationale and a countermeasure. The expert accepts or overrides every label, and overrides are logged.
- **Result (evaluation on invented process maps):** v2 matched 36 of 37 labels on the tuning maps and 20 of 20 on held-out maps. Confidence is not yet trustworthy: the model never says "low", and its one miss came back "high".

## Discover & Define

### Problem and opportunity

A current-state process map for something like invoice approval has 30 to 50 steps. In a Kaizen event, the facilitator and team go through them one by one: is this waiting, or inventory? Transportation, or motion? The labeling is necessary, but it isn't where the improvement happens. Teams new to Lean also confuse the similar wastes, which slows the discussion further.

Keyword rules don't solve it: "The clerk takes invoices to the manager's office on another floor" contains no waste word, and it is Transportation (the invoices move), not Motion. The model reads the step the way a practitioner would and explains its choice.

### Discovery

**Method:** simulated, drawn from my Lean Six Sigma practice. I wrote three personas and five invented process maps for generic processes (clinic check-in, invoice approval, new-hire onboarding, laptop repair, catering orders).

**Personas:** Rosa, a Black Belt who wants session time back; Devon, a process owner new to Lean; Kim, an operations director with more processes than experts.

**Insights:**
1. Most of the expert's value is in the disputed steps, not the obvious ones. That made confidence and a runner-up label core requirements.
2. Experts legitimately disagree on some steps: printed binders recycled unused are Overproduction to one practitioner and Inventory to another. The answer key records a defensible second label for 8 of 57 steps.
3. "Waste" can sound like blame. Labels describe the process, never the people doing it.

**What changed the first idea:** I first planned to apply labels automatically. I changed to expert review because a wrong label anchors a team's discussion, and the expert's judgment is the point of the session.

### Goals and success criteria

**Problem statement:** Lean experts need a reliable first-draft waste label for each process step, so session time goes to countermeasures.

| Goal | Measure |
| --- | --- |
| Labels the expert agrees with | Exact match ≥ 90% on held-out maps |
| Confidence that directs review | Every miss at medium or low confidence |
| The expert decides | Override rate below 30% in a pilot |

**Out of scope:** drawing maps, cycle-time measurement, prioritizing projects.

## Decide

### Options and decision

| Option | Value | Effort | Risk | Decision |
| --- | --- | --- | --- | --- |
| Definitions card and template (no AI) | Medium | Low | Still hours of labeling | Kept as training material |
| Keyword rules | Low | Low | Can't tell Transportation from Motion | Rejected |
| **LLM labels, expert review** | High | Medium | Confident wrong labels | **Chosen** |
| LLM labels applied automatically | High speed | Medium | No expert judgment | Rejected |

The deciding reason: the expert's judgment on the disputed steps is the valuable part, so the tool clears the obvious steps and points at the uncertain ones.

### Requirements

1. Every step gets one of the 9 labels, a rationale citing the step's words, and a countermeasure.
2. Given a result, each step shows a confidence and a runner-up, and the number of medium and low steps is shown above the table.
3. Given any step, when the expert picks a different label, the override log records it and the summary uses the expert's label.

**AI quality bar:** ≥ 90% exact match on held-out maps, with every miss at medium or low confidence. Full requirements in the [PRD](prd.md).

## Develop

### Design

Flow: paste steps → Classify → table with an editable Expert label column → summary and override log → download.

![Labeled clinic check-in map with confidence, runner-up and an editable Expert label column](images/labels-table.png)
*The expert changes a label right in the table. The line above the table says how many labels are medium or low confidence.*

![Waste summary by type and the override log](images/summary.png)
*The summary counts the expert's labels, not the AI's, and every override is logged with an optional note.*

**AI experience choices:**
- The runner-up label is always shown, because it's the label the expert is most likely to switch to.
- The summary and export use the expert's labels.
- Countermeasures are suggestions for the team to discuss, not a plan.

### Build

```mermaid
flowchart LR
  A[Process steps] --> B[Classifier: Haiku, forced tool call]
  B --> C[Label, runner-up, confidence, rationale, countermeasure]
  C --> D[Expert accepts or overrides]
  D --> E[Summary, override log, export]
  F[Invented maps + answer key] --> G[evaluate.py: exact match]
  C --> G
```

- **Synthetic data:** 57 invented steps across five maps; two maps held out and written before tuning.
- **Reliability:** one v2 run returned the steps as malformed JSON text, so the call now retries once.

| Run (evaluation results) | Exact match | Incl. defensible 2nd label | Misses at medium/low |
| --- | --- | --- | --- |
| v1, original 3 maps | 34 of 37 | 36 of 37 | 2 of 3 |
| v2, original 3 maps | 36 of 37 | 37 of 37 | 0 of 1 |
| v1, 2 held-out maps | 19 of 20 | 20 of 20 | 1 of 1 |
| v2, 2 held-out maps | 20 of 20 | 20 of 20 | none missed |

**What these numbers can't show:** I wrote each step to describe one waste clearly. Real process steps are vaguer ("AP processes invoice"), so real accuracy will be lower. On held-out maps, the v1-to-v2 gain is one step out of 20, which one run can't separate from noise.

## Launch

**Pilot:** CI leads use it to prepare current-state maps before Kaizen events for one quarter. Gate to widen: override rate below 30%.

**Customer pitch:** "Start your Kaizen event with every step labeled and the disputed ones flagged." **Main objection:** "My team learns Lean by labeling." The answer: use the rationales to teach, and have the team challenge the flagged steps first.

**Enablement:** a 20-minute session using the demo maps, practicing overrides and focusing on respect for people: waste is in the process, not the person.

## Measure

| Type | Metric | Target |
| --- | --- | --- |
| North star | Session time spent labeling | Under 20% (from about half; estimate) |
| Adoption | Kaizen events starting from a classified map | 50% in pilot |
| AI quality | Held-out exact match / misses flagged | ≥ 90% / 100% (v2: 100%, no misses; evaluation) |
| Guardrail | Expert override rate | Below 30% |

**Experiment:** alternate Kaizen events with and without the classifier for a quarter; time the labeling phase and compare the countermeasures chosen. No real-world results yet; all numbers are evaluations on invented maps.

## Responsible AI

1. **A confident wrong label anchors the team.** Mitigation: the expert reviews every label, the runner-up is shown, and calibration is tracked each release. Calibration is not yet good enough, so the expert should still check every label, not just flagged ones.
2. **"Waste" heard as blame.** Mitigation: labels describe the process, not people, and enablement covers respect for people.
3. **Skill erosion.** Mitigation: rationales and definitions are shown so the tool teaches the method rather than replacing it.

Model card: see the Responsible AI Evaluation Kit.

## Iterate

| Version | What changed | Why (evidence) | Result |
| --- | --- | --- | --- |
| v1 | Waste definitions prompt | Baseline | 34 of 37; never "low"; a wrong label at "high" |
| v2 | Runner-up label; confidence defined by how plausible the runner-up is; confusable pairs named | v1's confidence didn't separate right from wrong | 36 of 37, held-out 20 of 20; still never "low"; its one miss at "high" |

**Next cycle:** calibration. Options to test: ask for the runner-up's plausibility as a number and set the threshold from evaluation data; or run the classifier twice and flag steps where the runs disagree. I'll also add messier, realistic steps to the held-out set.

## Retrospective

**What worked:** writing the held-out maps first, and recording a defensible second label so the scoring reflects how Lean experts actually disagree.

**What I'd change:** I wrote the test steps too cleanly. A harder test set would have shown more about where the model struggles.

**Next iterations:** calibration; messier test steps; an option for two labels per step.

## How I used AI to build this

- **Stages:** Claude drafted the maps, prompts, scoring and app; I set the labels' definitions and the answer key's second labels. [Peppa: confirm you reviewed the 57 labels in `data/make_process_maps.py`, or adjust this line.]
- **A prompt change that helped accuracy but not calibration:** "Confidence: high only if the runner-up clearly does not fit; low if a Lean expert could reasonably choose it."
- **Where I limited the AI's fix:** after v1, the easy fix was to add tie-break rules for the exact steps it had missed. I limited v2 to textbook definitions of the confusable pairs so the held-out test stays fair, and I report calibration as open rather than calling v2 a full success.
- **Time:** about 3 hours (estimate), versus an estimated 2 days without AI.
