# PRD: Lean Waste Classifier

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

## 1. Document information

| Field | Value |
| --- | --- |
| Product | Lean Waste Classifier |
| Author | Topaz Montague |
| Status | Approved for prototype |
| Version | 1.0 |
| Last updated | December 9, 2026 |
| Related | [Case study](case-study.md) · [Evaluation summary](evaluation.json) · [Code](../) |

## 2. Summary

In a Kaizen event, an expert walks the team through every step of a process map and names the waste in each one. It takes hours, and the first pass is mostly labeling, not improving. The classifier gives every step a first-draft label (one of the 8 Lean wastes or Value-adding), a rationale and a countermeasure, so the expert spends the session reviewing and deciding instead of labeling from scratch.

## 3. Problem statement

- **Who:** continuous improvement leads, Lean practitioners and the process owners they facilitate.
- **Evidence (simulated discovery, drawn from the author's Lean Six Sigma practice):** a 40-step current-state map can take a half-day session to classify; teams new to Lean also confuse similar wastes (Inventory vs Waiting, Motion vs Transportation), which slows the discussion.
- **Cost of doing nothing:** fewer processes reviewed, and less session time spent on countermeasures.

## 4. Goals and non-goals

**Goals** (each tied to a metric in section 12)
- G1. A first-draft label for every step that an expert agrees with most of the time.
- G2. Confidence that tells the expert which labels to check first.
- G3. The expert decides every label; overrides are logged.

**Non-goals**
- Drawing process maps or value stream maps.
- Measuring cycle times or calculating process efficiency.
- Prioritizing improvement projects.

## 5. Users and personas

| Persona | Role | Goal | Pain point | Decision they make |
| --- | --- | --- | --- | --- |
| Rosa | Continuous improvement lead (Black Belt) | More session time on countermeasures | Hours spent labeling steps | Final label for each step |
| Devon | Process owner, new to Lean | Understand where the waste is | Unsure which waste is which | Which countermeasures to try |
| Kim | Operations director | Improvement across more processes | Few experts, many processes | Which processes to review next |

## 6. User stories

- US-1. As Rosa, I want every step labeled with a reason, so that I start the session from a draft. Priority: Must
- US-2. As Rosa, I want to see which labels are uncertain, so that I check those first. Priority: Must
- US-3. As Rosa, I want to override any label and note why, so that the final map is mine and the record shows it. Priority: Must
- US-4. As Devon, I want a countermeasure for each waste, so that the team has a starting point. Priority: Should
- US-5. As Kim, I want a summary by waste type and an export, so that I can compare processes. Priority: Should

## 7. Decision record

| Option | Value to users | Effort | Risk | Decision |
| --- | --- | --- | --- | --- |
| A. Waste definitions card and a facilitation template (no AI) | Medium | Low | Still hours of labeling | Kept as the training material; not the product |
| B. Keyword rules ("wait" → Waiting) | Low | Low | "Walks invoices upstairs" is Transportation, not Motion; rules can't tell | Rejected |
| C. LLM labels with expert review | High | Medium | Confident wrong labels | **Chosen** |
| D. LLM labels applied automatically | High speed | Medium | No expert judgment; wrong labels reach the improvement plan | Rejected |

- **Criteria, in order:** the expert stays the decision maker; labels come with reasons; it saves session time.
- **What would reopen this decision:** expert override rates above 30% in a pilot.

## 8. Functional requirements

| ID | Requirement | Story | Priority | Acceptance criteria |
| --- | --- | --- | --- | --- |
| FR-1 | Label every step | US-1 | Must | Given a list of up to 4,000 characters, when the user clicks Classify, then every step gets exactly one of the 9 labels, a rationale and a countermeasure |
| FR-2 | Confidence and runner-up | US-2 | Must | Given a result, then each step shows a confidence (high, medium, low) and a runner-up label, and the count of medium and low steps is shown above the table |
| FR-3 | Expert override with log | US-3 | Must | Given any step, when the expert picks a different Expert label, then the override log shows the step, AI label, expert label and note, and the summary uses the expert label |
| FR-4 | Countermeasures | US-4 | Should | Given a waste label, then the countermeasure names a concrete change, not a restated problem |
| FR-5 | Summary and export | US-5 | Should | Given a reviewed map, then the user sees value-adding steps, waste counts by type and overrides, and can download Markdown and CSV |

## 9. AI requirements

| Area | Requirement |
| --- | --- |
| Approach | Claude Haiku with a forced tool call (`submit_labels`) |
| Inputs and outputs | In: numbered steps (≤ 4,000 characters). Out: per step, label, runner-up, confidence, rationale, countermeasure |
| Data | No training. Evaluation: 5 invented maps, 57 steps, answer key with a defensible second label where experts could disagree (2 maps held out, written before tuning) |
| Quality bar | Exact match ≥ 90% on held-out maps; every miss at medium or low confidence |
| Explainability | Each rationale cites the words in the step; the runner-up label is shown |
| Human in the loop | The expert accepts or overrides every label; overrides are logged |
| Fallback | Malformed output retried once; on API error, a message and demo mode |
| Speed and cost | One call per map, about 10 to 20 seconds; about $0.01 per map (estimate). Live mode capped at 5 runs per session |
| Evaluation | `evaluate.py` exact match against the key; rerun on every prompt change, always including held-out maps |

## 10. Non-functional requirements

- **Privacy and security:** prototype stores nothing; users are asked to paste invented or non-confidential steps. API key in Streamlit secrets.
- **Accessibility:** labels and confidence shown as text; chart values also in the CSV.
- **Performance:** a 15-step map labeled in under 20 seconds.
- **Compliance awareness:** process maps can describe regulated work (for example patient intake); a production version needs a data agreement and no patient data in steps.

## 11. User experience

- **Flow:** paste steps → Classify → table with AI label, confidence, runner-up and editable Expert label → summary, override log → download.
- **States:** first use (prefilled example); loading (spinner); uncertain labels (count shown above the table); error (message, demo mode offered); cap reached (prompt to use demo mode).

## 12. Success metrics

| Type | Metric | Baseline | Target |
| --- | --- | --- | --- |
| North star | Kaizen session time spent labeling steps | About half the session (estimate) | Under 20% |
| Adoption | Share of Kaizen events that start from a classified map | 0% | 50% in pilot |
| AI quality | Exact match, held-out maps | v1: 19 of 20 (evaluation) | ≥ 90%; v2: 20 of 20 |
| AI quality | Misses flagged medium or low | v1: 3 of 4 overall (evaluation) | 100%; v2: 0 of 1 |
| Guardrail | Expert override rate | n/a | Below 30% |

## 13. Experiment and rollout plan

- **Hypothesis:** starting from a classified map halves the time spent labeling without changing the countermeasures the team chooses.
- **Design:** alternate Kaizen events with and without the classifier for one quarter; time the labeling phase; compare override rates and the countermeasures chosen.
- **Rollout:** expert self-use when preparing → facilitated sessions → process owners self-serve with expert sign-off.

## 14. Risks and responsible AI

| Risk | Who could be harmed | Likelihood | Impact | Mitigation | Owner |
| --- | --- | --- | --- | --- | --- |
| Confident wrong label anchors the team | Process owners, the improvement plan | Medium | Medium | Expert reviews every label; runner-up shown; calibration tracked each release | Product manager |
| "Waste" framing read as blame on staff | Frontline staff | Medium | High | Labels describe the process, not people; enablement covers respect for people | CI lead |
| Over-reliance replaces Lean skill building | New practitioners | Medium | Medium | Rationale and definitions shown; used to teach, not skip, the method | CI lead |
| Sensitive process details sent to a third party | Organization, patients | Low | High | Prototype: invented data only; production: data agreement, no patient data | Security lead |

## 15. Dependencies and assumptions

- The 8 wastes are a shared vocabulary for the users.
- Short, single-action steps; long, compound steps make one label per step ambiguous.
- Invented steps are clearer than real ones, so real accuracy will be lower (see the case study).

## 16. Open questions

- [ ] Should a step be allowed two labels when it has two wastes?
- [ ] Should "necessary but non-value-adding" be a separate label?
- [ ] What override rate should trigger a prompt review?

## 17. Milestones

| Milestone | Exit criteria | Target date |
| --- | --- | --- |
| Prototype and evaluation | v2 evaluated on original and held-out maps | Dec 9, 2026 |
| Demo live | Streamlit app and site demo published | Dec 9, 2026 |

## 18. Iteration plan and log

- **Cadence:** rerun the evaluation on every prompt or model change; add messier, real-world-style steps to the held-out set each cycle.
- **What gets revisited:** confidence calibration (not yet met).

| Version | Date | Change | Evidence | Result |
| --- | --- | --- | --- | --- |
| v1 | Dec 9, 2026 | Waste definitions prompt | 34 of 37; never used "low"; 1 of 3 misses at high | Accurate, poorly calibrated |
| v2 | Dec 9, 2026 | Runner-up label; confidence defined by the runner-up; confusable pairs named | 36 of 37 original, 20 of 20 held-out; still never "low"; its 1 miss at high | Adopted for accuracy and the runner-up; calibration still open |

All results are evaluations on invented process maps, one run per version.

## 19. Appendix

- Prompts: `classifier.py` (`PROMPTS["v1"]`, `["v2"]`)
- Maps and answer key: `data/make_process_maps.py`, `data/process_maps.json`
- Raw results: `data/eval_*.json`
- Model: `claude-haiku-5-5`, forced tool choice, `max_tokens` 4,000
