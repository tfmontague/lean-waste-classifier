# Lean Waste Analyzer

**From a photo, PDF or list of the current state to a reasoned future state, with the Lean expert deciding every change.**

| | |
| --- | --- |
| **Role** | Product manager (solo build with AI assistance) |
| **Timeline** | December 2026, about one day |
| **AI technique** | Multimodal extraction, LLM classification and LLM redesign, each with expert review |
| **Tools** | Claude Haiku 5.5, Python, Streamlit, SVG |
| **Links** | [Try it](https://portfolio.lean6.org/projects/lean-waste-classifier-demo.html) · [Live app](https://lean-waste-classifier.streamlit.app/) · [PRD](prd.md) · [Code](https://github.com/tfmontague/lean-waste-classifier) · [Full case study](https://github.com/tfmontague/lean-waste-classifier/blob/main/docs/case-study.md) |

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

## Summary

- **Problem:** in a Kaizen event, redrawing the current state and labeling each step's waste can take half the session, before anyone designs the future state.
- **Solution:** paste steps or upload a document or picture of the map. The app draws the flow, labels the waste in every step and proposes a future state with each change tied to the waste it removes. The expert overrides labels and accepts or rejects every change.
- **Result (evaluation on invented processes):** waste labels matched an answer key on about 19 of 20 held-out steps (3 runs). The full pipeline went from passing 1 of 7 inputs to 5 of 7, after moving step extraction from the model to code. No proposal removed a value-adding step.

## Roadmap highlights

The project began in **Discover & Define**, where I saw that Kaizen teams spend half a session redrawing and labeling the current state. The first version stopped at waste labels, but a team needs the future state.

In the **Decide** phase, a flow from current state to waste to future state, with the expert deciding at each stage, beat labels alone and a fully automatic redesign.

During **Develop**, I built an app that takes pasted text, a PDF or a picture, draws horizontal swimlanes, labels each step's waste and proposes changes tied to the waste they remove.

For **Launch**, the plan is a one-quarter pilot preparing Kaizen events, gated on low extraction errors and an accept rate above 50%.

When it came to **Measure**, about 94% of held-out labels matched the answer key, 5 of 7 inputs passed every guardrail, and no value-adding step was ever removed (evaluation).

Finally, in **Iterate**, the automated checks passed while the model was inventing steps. Moving list handling from the model into code made extraction exact on 5 of 5 lists.

## Discover & Define

### Problem and opportunity

Current-state maps reach a Kaizen event as whiteboard photos, SOP documents or lists in an email. The facilitator redraws the map, then the team goes step by step: is this waiting or inventory? Only after that does the session get to the future state, the part that changes anything. Teams new to Lean also confuse similar wastes, and future-state ideas often can't say which waste they remove.

A checklist can't read a photo of a swimlane, and keyword rules can't tell that "the clerk takes invoices to the manager's office" is Transportation (the invoices move), not Motion. The model can read all three formats, explain each label and draft a redesign. A person still has to judge whether a change fits the organization.

### Discovery

**Method:** simulated, drawn from my Lean Six Sigma practice and from an earlier interactive demo I built for my consulting site. I wrote three personas, five invented process maps, an invented swimlane picture and an invented PDF procedure.

**Personas:** Rosa, a Black Belt who wants session time back; Devon, a process owner new to Lean; Kim, an operations director with more processes than experts.

**Insights:**
1. The expert's value is in the disputed labels and the redesign, not the obvious labels. That made confidence, a runner-up label and accept/reject core requirements.
2. A waste label is a diagnosis; the team needs the future state. This changed the scope (see below).
3. Every future-state change should say which waste it removes, or it is just an opinion.

**What changed the first idea:** version 1.0 only labeled waste. Reviewing it against how I actually run Kaizen events, it stopped at the diagnosis and left the team to build the future state by hand. Version 2.0 covers current state → waste → future state.

### Goals and success criteria

**Problem statement:** Lean experts need to get from any current-state format to a reasoned future-state draft quickly, without giving up their judgment.

| Goal | Measure |
| --- | --- |
| Faithful current state | Pasted lists extracted exactly (text and order) |
| Labels the expert agrees with | ≥ 90% exact match on held-out maps |
| Safe, traceable future state | Zero value-adding steps removed; every change tied to its waste |
| The expert decides | Accept rate above 50% in a pilot |

**Out of scope:** cycle-time metrics, implementing changes, designing AI agents into the process.

## Decide

### Options and decision

| Option | Value | Effort | Risk | Decision |
| --- | --- | --- | --- | --- |
| Definitions card and template (no AI) | Medium | Low | Still hours of work | Kept as training material |
| Waste labels only (v1.0) | Medium | Low | Stops at diagnosis | Superseded |
| **Current → waste → future, expert decides** | High | Medium | Bad extraction or redesign | **Chosen** |
| Automatic redesign, no review | High speed | Medium | Could remove controls | Rejected |

The deciding reason: the redesign is where the value is, and an expert accepting each traceable change keeps it safe.

### Requirements

1. Given a pasted list, the steps keep its exact text and order; given a PDF or picture, every step appears in order with its role.
2. Every proposed change names the waste it removes, and the future-state flow includes it only after the expert accepts it.
3. The app flags any removed value-adding step, change not tied to its waste, change without new wording, or step both changed and replaced.

**AI quality bar:** labels ≥ 90% on held-out maps; pasted lists exact; zero value-adding steps removed. Full requirements in the [PRD](prd.md).

## Develop

### Design

Flow: paste or upload → current-state flow colored by waste → waste table with overrides → proposed changes with guardrail flags → accept or reject → future-state flow and before/after.

![Current state drawn from an uploaded picture of a swimlane map, colored by waste](images/current-state.png)
*The picture was an invented swimlane drawing. The app read 8 steps and 3 roles and redrew them as horizontal swimlanes: roles as rows, steps left to right, dashed lines for hand-offs, each step colored by its waste.*

![Waste table and proposed changes with a guardrail flag](images/waste-analysis.png)
*Each change names the waste it removes. The guardrail flags step 8, which is both automated and replaced by a new step, so the expert accepts only one.*

![Future-state flow built from accepted changes](images/future-state.png)
*Only accepted changes appear. With the duplicate left undecided, the flow drops from 8 steps to 6 and from 3 people hand-offs to 2.*

**AI experience choices:**
- Labels are colors on the flow and rows in the table, and overriding one recolors the flow.
- Guardrail flags sit next to the affected change, not in a separate report.
- Undecided changes leave the current step as it is, so nothing changes by default.

### Build

```mermaid
flowchart LR
  A[Paste / upload] --> B{Pasted list?}
  B -- yes --> C[Code keeps steps; model adds roles]
  B -- no --> D[Model extracts steps from prose, PDF or image]
  C --> E[Waste labels]
  D --> E
  E --> F[Expert overrides]
  F --> G[Future-state proposal]
  G --> H[Guardrail checks]
  H --> I[Expert accepts or rejects]
  I --> J[Future-state flow + export]
```

- **Synthetic data:** 57 invented steps in five maps (two held out, written before tuning), plus an invented swimlane picture and PDF procedure.
- **Evaluation:** exact match for labels; rule-based checks for the pipeline. No judge model.

| Evaluation results | v1 | Latest |
| --- | --- | --- |
| Labels, exact match (original 37 steps), first run | 34 | 36 (v2) |
| Labels, exact match (held-out 20 steps), first run | 19 | 20 (v2) |
| Pasted lists extracted exactly | 0 of 5 | 5 of 5 (pipeline v3) |
| Inputs passing all guardrails | 1 of 7 | 5 of 7 (pipeline v3) |
| Value-adding steps removed | 0 | 0 |

**Repeat runs of the labels (from the Responsible AI Evaluation Kit).** The first runs suggested v2 labeled better than v1. Three runs each say otherwise: the difference is within run-to-run variation, so v2 is kept for its runner-up label, not for accuracy.

| Prompt (3 runs each) | Exact match, original 37 steps | Exact match, held-out 20 steps | Incl. a defensible 2nd label |
| --- | --- | --- | --- |
| Labels v1 | 34 to 35 (average 34.3) | 19 to 20 (average 19.7) | 36 to 37 of 37; 20 of 20 |
| Labels v2 | 34 to 35 (average 34.7) | 18 to 19 (average 18.7) | 37 of 37; 20 of 20 |

## Launch

**Pilot:** CI leads use it to prepare Kaizen events for one quarter. Gate to widen: extraction errors under 10% of steps on real inputs and an accept rate above 50%.

**Customer pitch:** "Bring the photo of your whiteboard; leave with a future-state draft you've approved line by line." **Main objection:** "Automation in the future state will scare my frontline staff." The answer: changes describe work removed, not people, and the expert decides each one.

**Enablement:** a 30-minute session using the demo, practicing overrides and rejections, with a module on respect for people.

## Measure

| Type | Metric | Target |
| --- | --- | --- |
| North star | Session time before future-state design starts | Under 20% (from about half; estimate) |
| Adoption | Kaizen events starting from an analyzed map | 50% in pilot |
| AI quality | Held-out labels / pasted lists exact / inputs passing guardrails | ≥ 90% / 100% / rising (now about 94% over 3 runs, 100%, 5 of 7; evaluation) |
| Guardrail | Value-adding steps removed; accept rate | 0; above 50% |

**Experiment:** alternate Kaizen events with and without the analyzer for a quarter, timing each phase. No real-world results yet; all numbers are evaluations on invented processes.

## Responsible AI

1. **The current state gets changed in reading.** This happened in pipeline v1: a 12-step list became 17 steps, including a check that wasn't in the input. Now code keeps pasted lists exactly, and steps from pictures and PDFs are shown before any redesign.
2. **The redesign removes something that matters.** Value-adding steps can't be removed, controls are simplified rather than dropped, and the expert accepts each change.
3. **People hear "waste" as blame and "automate" as job loss.** Labels describe the process, and enablement covers respect for people.

Model card: see the Responsible AI Evaluation Kit.

## Iterate

| Version | What changed | Why (evidence) | Result |
| --- | --- | --- | --- |
| Labels v2 | Runner-up label; confidence tied to it | v1 never said "low" | First run 36 of 37, held-out 20 of 20; 3 runs show no real accuracy change; calibration still open |
| Pipeline v1 | Extraction, flows, future state | New scope | Guardrails passed, but reading the outputs found invented steps and duplicates. Added 3 checks: 1 of 7 pass |
| Pipeline v2 | Stricter prompts | v1 errors | Model still reordered lists "logically" |
| Pipeline v3 | Code keeps pasted lists; model only adds roles | Prompts couldn't guarantee fidelity | Lists 5 of 5 exact; 5 of 7 pass; 2 flagged to the expert |

**Next cycle:** confirm steps extracted from pictures and PDFs before labeling; test handwritten whiteboard photos; fix label calibration.

## Retrospective

**What worked:** reading the outputs, not just the scores. The first pipeline passed every automated check and was still wrong in ways the checks didn't cover.

**What I'd change:** decide earlier what code should guarantee. Keeping the user's own list intact was never a job for the model.

**Next iterations:** extraction confirmation step; messier inputs; label calibration.

## How I used AI to build this

- **Stages:** Claude drafted the maps, sample uploads, prompts, checks and app; I set the scope, the label definitions and the guardrail rules, and reviewed every output. [Peppa: confirm you reviewed the 57 labels in `data/make_process_maps.py`, or adjust this line.]
- **A prompt line that held:** "Never remove or combine away a Value-adding step. You may simplify it." Zero value-adding steps were removed in every run.
- **Where I overrode AI:** the model kept reordering pasted steps into what it judged a more logical sequence. I took that job away from it and kept the list in code.
- **Time:** about 6 hours across both versions (estimate), versus an estimated 3 days without AI.
