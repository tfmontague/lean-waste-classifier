# PRD: Lean Waste Analyzer

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

## 1. Document information

| Field | Value |
| --- | --- |
| Product | Lean Waste Analyzer (repository: lean-waste-classifier) |
| Author | Topaz Montague |
| Status | Approved for prototype |
| Version | 2.0 (v1.0 covered waste labeling only) |
| Last updated | December 9, 2026 |
| Related | [Case study](case-study.md) · [Evaluation summary](evaluation.json) · [Code](../) |

## 2. Summary

In a Kaizen event, a team maps the current state, finds the waste in each step and designs a future state. The mapping and labeling take hours before any improvement is discussed. The analyzer takes the current state as pasted steps, a document or a picture of a process map; draws the flow; labels the waste in each step; and proposes a future state with every change tied to the waste it removes. The Lean expert overrides any label and accepts or rejects every change, and the future-state flow is built only from accepted changes.

## 3. Problem statement

- **Who:** continuous improvement leads, Lean practitioners and the process owners they facilitate.
- **Evidence (simulated discovery, drawn from the author's Lean Six Sigma practice):** current-state maps arrive as whiteboard photos, SOP documents or lists; redrawing and labeling a 30 to 50 step map can take half a session. Teams new to Lean confuse similar wastes, and future-state ideas often aren't traced back to the waste they remove.
- **Cost of doing nothing:** fewer processes reviewed, less session time for countermeasures, and future states that can't explain why each change was made.

## 4. Goals and non-goals

**Goals** (each tied to a metric in section 12)
- G1. Turn any common current-state format into a correct, ordered flow.
- G2. Label waste the expert agrees with, and show which labels to check first.
- G3. Propose a future state where every change is traceable to a waste and nothing value-adding is lost.
- G4. The expert decides every label and every change; the record shows what was decided.

**Non-goals**
- Cycle-time measurement, takt time or value stream metrics.
- Implementing the future state (system changes, training).
- Designing AI agents into the process (out of scope for this version).

## 5. Users and personas

| Persona | Role | Goal | Pain point | Decision they make |
| --- | --- | --- | --- | --- |
| Rosa | Continuous improvement lead (Black Belt) | Session time spent on the future state | Hours redrawing and labeling | Final labels and which changes to adopt |
| Devon | Process owner, new to Lean | See where the waste is and why | Unsure which waste is which | Which changes his team will try |
| Kim | Operations director | Improvement across more processes | Few experts, many processes | Which processes to review next |

## 6. User stories

- US-1. As Rosa, I want to upload a photo, PDF or list of the current state, so that I don't have to retype or redraw it. Priority: Must
- US-2. As Rosa, I want every step labeled with a reason, runner-up and confidence, so that I check the uncertain ones first. Priority: Must
- US-3. As Rosa, I want to override labels and note why, so that the analysis is mine. Priority: Must
- US-4. As Rosa, I want a proposed future state with each change tied to the waste it removes, so that the team starts from a reasoned draft. Priority: Must
- US-5. As Rosa, I want to accept or reject each change and see the future flow update, so that only changes I approve go forward. Priority: Must
- US-6. As Kim, I want before/after steps and hand-offs and an export, so that I can compare processes. Priority: Should

## 7. Decision record

| Option | Value to users | Effort | Risk | Decision |
| --- | --- | --- | --- | --- |
| A. Definitions card and facilitation template (no AI) | Medium | Low | Still hours of labeling | Kept as training material |
| B. Waste labels only (v1.0 of this product) | Medium | Low | Stops at diagnosis; the team still builds the future state by hand | Superseded |
| C. Current state → waste → future state, expert decides at each stage | High | Medium | Bad extraction or redesign misleads the team | **Chosen** |
| D. Fully automatic redesign, no review | High speed | Medium | No expert judgment; could remove controls or value-adding work | Rejected |

- **Criteria, in order:** the expert stays the decision maker; every change traceable to a waste; saves session time.
- **What would reopen this decision:** experts rejecting most proposed changes in a pilot, or extraction errors on real inputs above 10% of steps.

## 8. Functional requirements

| ID | Requirement | Story | Priority | Acceptance criteria |
| --- | --- | --- | --- | --- |
| FR-1 | Read common formats | US-1 | Must | Given pasted text or a .txt, .csv, .docx, .pdf, .png, .jpg or .webp file up to 5 MB, when the user clicks Analyze, then the app shows ordered steps with a role for each; given a pasted list, then the steps keep the list's exact text and order |
| FR-2 | Current-state flow | US-1 | Must | Given extracted steps, then a flowchart shows every step in order, grouped by role, with decision points marked and each step colored by its waste |
| FR-3 | Waste labels | US-2 | Must | Given steps, then each gets one of the 9 labels, a runner-up, a confidence, a rationale citing the step's words and a countermeasure; the number of medium and low labels is shown |
| FR-4 | Label override | US-3 | Must | Given any step, when the expert changes its label, then the override is logged, the flow recolors and the future-state proposal uses the expert's label |
| FR-5 | Future-state proposal | US-4 | Must | Given labels, then every step gets an action (keep, remove, simplify, automate, combine, move) naming the waste it removes, plus up to 3 new steps naming the steps they replace |
| FR-6 | Guardrails | US-4 | Must | Given a proposal, then the app flags any removed value-adding step, change not tied to the step's own waste, change without new wording, or step both changed and replaced |
| FR-7 | Accept or reject | US-5 | Must | Given a proposed change, then it starts Undecided, and the future-state flow includes it only after Accept |
| FR-8 | Summary and export | US-6 | Should | Given a reviewed analysis, then the app shows steps and people hand-offs before and after, and exports Markdown (with both diagrams) and CSV |

## 9. AI requirements

| Area | Requirement |
| --- | --- |
| Approach | Claude Haiku, forced tool calls at each stage: roles (pasted lists) or extraction (prose, PDF, image), waste labels, future-state proposal |
| Inputs and outputs | In: text ≤ 4,000 characters or a file ≤ 5 MB. Out: steps with roles; labels; changes and new steps; summary |
| Data | No training. Evaluation: 5 invented maps (57 steps) with an answer key, 2 held out; 1 invented picture of a swimlane map and 1 invented PDF procedure |
| Quality bar | Labels: ≥ 90% exact match on held-out maps. Extraction: pasted lists exact (text and order). Future state: zero value-adding steps removed; every other guardrail flag shown to the expert |
| Explainability | Rationale per label; waste and rationale per change; guardrail flags next to the affected change |
| Human in the loop | Expert overrides labels and accepts or rejects every change; nothing applies automatically |
| Fallback | Malformed output retried; on API error, a message and demo mode; non-process input returns a note instead of steps |
| Speed and cost | 2 calls to analyze, 1 for the future state; about $0.03 per full run (estimate). Live mode capped at 5 runs per session |
| Evaluation | `evaluate.py` (labels, exact match) and `run_pipeline.py` (extraction fidelity and guardrails), rerun on every prompt change |

## 10. Non-functional requirements

- **Privacy and security:** prototype stores nothing; users are asked to use invented or non-confidential processes. API key in Streamlit secrets. Diagrams render with model text escaped and Mermaid in strict mode.
- **Accessibility:** labels and changes are text; colors repeat what the table says.
- **Performance:** a 15-step process analyzed in under 30 seconds; future state in under 20.
- **Compliance awareness:** maps can describe regulated work (for example patient intake). No patient data in steps; a production version needs a data agreement.

## 11. User experience

- **Flow:** paste or upload → Analyze → current-state flow and waste table → overrides → Propose future state → accept/reject changes → future-state flow and before/after → download.
- **States:** first use (example text); loading (spinner per stage); not a process (note shown); guardrail flags (warning listing the affected steps); error (message, demo mode offered); cap reached.

## 12. Success metrics

| Type | Metric | Baseline | Target |
| --- | --- | --- | --- |
| North star | Kaizen session time before future-state design starts | About half the session (estimate) | Under 20% |
| Adoption | Kaizen events that start from an analyzed map | 0% | 50% in pilot |
| AI quality | Held-out label exact match | v1: 19.7 of 20 average (evaluation, 3 runs) | ≥ 90%; v2: 18.7 of 20 average |
| AI quality | Pasted lists extracted exactly | Pipeline v1: 0 of 5 (evaluation) | 100%; v3: 5 of 5 |
| AI quality | Inputs passing all guardrails | Pipeline v1: 1 of 7 (evaluation) | Rising each release; v3: 5 of 7 |
| Guardrail | Value-adding steps removed | 0 (evaluation) | Always 0 |
| Guardrail | Share of proposed changes the expert accepts | n/a | Above 50%; lower means noise |

## 13. Experiment and rollout plan

- **Hypothesis:** starting from an analyzed map halves the time before future-state design, without lowering the quality of the future state (judged by the CI lead).
- **Design:** alternate Kaizen events with and without the analyzer for a quarter; time each phase; compare accepted-change rates.
- **Rollout:** CI leads prepare sessions → facilitated sessions → process owners self-serve with expert sign-off.

## 14. Risks and responsible AI

| Risk | Who could be harmed | Likelihood | Impact | Mitigation | Owner |
| --- | --- | --- | --- | --- | --- |
| Extraction changes the process (adds, drops, reorders steps) | Team, improvement plan | Happened in pipeline v1 | High | Pasted lists kept by code; extracted steps shown in the flow and table before any future state is proposed | Product manager |
| Future state removes a needed control or value-adding work | Customers, compliance | Medium | High | Rule against it in the prompt; guardrail check; expert accepts each change | Product manager |
| Confident wrong waste label | Team discussion | Medium | Medium | Runner-up shown; calibration tracked; expert reviews all labels | Product manager |
| "Waste" heard as blame; automation heard as job loss | Frontline staff | Medium | High | Labels describe the process; enablement on respect for people; changes framed as work removed, not people | CI lead |
| Sensitive process details sent to a third party | Organization, patients | Low | High | Prototype: invented data; production: data agreement, no patient data | Security lead |

## 15. Dependencies and assumptions

- The 8 wastes are a shared vocabulary for the users.
- Pictures of maps are legible; handwritten whiteboards will extract less reliably (untested).
- Invented steps are cleaner than real ones, so real accuracy will be lower.

## 16. Open questions

- [ ] Should extracted steps from a picture or PDF be confirmed by the user before labeling?
- [ ] Should a step be allowed two wastes?
- [ ] When should the future state include AI agents or automation beyond simple system steps?

## 17. Milestones

| Milestone | Exit criteria | Target date |
| --- | --- | --- |
| Waste labels evaluated (v1.0) | v2 labels on original and held-out maps | Dec 9, 2026 |
| Full pipeline evaluated (v2.0) | Pipeline v3 on 7 inputs | Dec 9, 2026 |
| Demo live | Streamlit app and site demo published | Dec 9, 2026 |

## 18. Iteration plan and log

- **Cadence:** rerun both evaluations on every prompt or model change; add messier inputs (handwritten maps, vague steps) each cycle.
- **What gets revisited:** label calibration; the two remaining guardrail flags.

| Version | Date | Change | Evidence | Result |
| --- | --- | --- | --- | --- |
| Labels v1 | Dec 9, 2026 | Waste definitions prompt | 34 of 37; never "low"; a miss at "high" | Accurate, poorly calibrated |
| Labels v2 | Dec 9, 2026 | Runner-up label; confidence defined by runner-up | First run 36 of 37, held-out 20 of 20; 3 runs each show no accuracy difference from v1; calibration unchanged | Adopted for the runner-up label |
| Pipeline v1 | Dec 9, 2026 | Extraction, flows, future state | Guardrails passed, but manual review found invented steps, changes with no wording, duplicates | Added 3 checks: 1 of 7 inputs pass |
| Pipeline v2 | Dec 9, 2026 | Stricter extraction and future-state prompts | Model still reordered pasted lists (partial run) | Prompt alone not enough |
| Pipeline v3 | Dec 9, 2026 | Code keeps pasted lists; model adds roles only | Extraction 5 of 5 exact; 5 of 7 pass all checks; 0 value-adding removed | Adopted; 2 flags shown to expert |

All results are evaluations on invented processes. Label results were repeated 3 times per version in the Responsible AI Evaluation Kit; pipeline results are one run per version.

## 19. Appendix

- Prompts: `classifier.py` (labels v1, v2), `process.py` (extraction v1, v2, roles; future state v1, v2)
- Maps, answer key and sample uploads: `data/make_process_maps.py`, `data/process_maps.json`, `data/samples/`
- Raw results: `data/eval_*.json` (labels), `data/pipeline_*.json` (full pipeline)
- Model: `claude-haiku-5-5`, forced tool choice, `max_tokens` 2,000 to 5,000 by stage
