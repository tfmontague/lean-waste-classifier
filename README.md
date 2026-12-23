# Lean Waste Analyzer

From current state to future state, with a Lean expert deciding at every step. Paste the steps of a process, or upload a document or a picture of the process map. The app draws the current-state flow, labels the waste in every step (one of the 8 Lean wastes or Value-adding) and proposes a future state. The expert overrides any label and accepts or rejects every proposed change; the future-state flow is built from accepted changes only.

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

| | |
| --- | --- |
| **AI technique** | Multimodal extraction, LLM classification and LLM redesign, each with expert review |
| **Demo** | [Live app](https://portfolio.lean6.org/app/lean-waste-analyzer/) on the portfolio (saved results, never sleeps) · [Streamlit app](https://lean-waste-classifier.streamlit.app/) to run your own process (capped live mode) |
| **Case study** | [docs/case-study.md](docs/case-study.md) |
| **PRD** | [docs/prd.md](docs/prd.md) |

## How it works

| Stage | What happens | Where |
| --- | --- | --- |
| Read | Text, .docx, PDF or image in. A pasted list keeps its exact text and order (code), and the model only adds the role and decision points. Prose, PDFs and pictures go through full extraction. | `process.py` `extract()` |
| Current state | Horizontal swimlane map (SVG): roles as rows, steps left to right, hand-offs dashed, colored by waste | `process.py` `swimlane_svg()` |
| Waste | One label per step, with runner-up, confidence, rationale and countermeasure | `classifier.py` |
| Future state | A proposed change per step (keep, remove, simplify, automate, combine, move) plus up to 3 new steps, each tied to the waste it removes | `process.py` `propose_future_state()` |
| Guardrails | Rule-based checks: no value-adding step removed, every change tied to its own waste, no change without new wording, no step both changed and replaced | `process.py` `guardrails()` |
| Decide | The expert accepts or rejects each change; the future flow uses accepted changes only | `app.py` |

## Results (evaluation on invented processes)

**Waste labels**, exact match against an answer key (first run per version):

| Run | Exact match | Incl. a defensible 2nd label |
| --- | --- | --- |
| v1, original 3 maps | 34 of 37 | 36 of 37 |
| v2, original 3 maps | 36 of 37 | 37 of 37 |
| v1, 2 held-out maps | 19 of 20 | 20 of 20 |
| v2, 2 held-out maps | 20 of 20 | 20 of 20 |

**Full pipeline**, rule-based checks on 7 inputs (5 text maps, 1 picture, 1 PDF):

| Run | Text maps extracted exactly | Inputs passing all checks |
| --- | --- | --- |
| v1 (model extracts and rewrites) | 0 of 5 | 1 of 7 |
| v3 (code keeps the list; model adds roles) | 5 of 5 | 5 of 7 |

Repeat runs (3 each, in the [Responsible AI Evaluation Kit](https://github.com/tfmontague/responsible-ai-kit)) show the label difference between v1 and v2 is within run-to-run variation:

| Prompt (3 runs each) | Exact match, original 37 steps | Exact match, held-out 20 steps | Incl. a defensible 2nd label |
| --- | --- | --- | --- |
| Labels v1 | 34 to 35 (average 34.3) | 19 to 20 (average 19.7) | 36 to 37 of 37; 20 of 20 |
| Labels v2 | 34 to 35 (average 34.7) | 18 to 19 (average 18.7) | 37 of 37; 20 of 20 |

Pipeline: one run per version. The two v3 inputs that fail are flagged in the app for the expert (a step both automated and replaced by a new step).

## Run it

```bash
pip install -r requirements.txt
# put ANTHROPIC_API_KEY = "..." in .streamlit/secrets.toml (git-ignored)
python data/make_process_maps.py
python evaluate.py v2            # waste labels; add "holdout" for held-out maps
python run_pipeline.py v3        # full pipeline on maps + sample uploads in data/samples
streamlit run app.py
```
