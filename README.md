# Lean Waste Classifier

Paste the steps of a process map. Each step is tagged with one of the 8 Lean wastes or Value-adding, with a confidence, a rationale and a countermeasure. The process improvement expert accepts or overrides every label, and overrides are logged.

> Independent portfolio project built with synthetic data. Not affiliated with or endorsed by any employer or client.

| | |
| --- | --- |
| **AI technique** | LLM classification with human review |
| **Demo** | Instant demo on the [portfolio](https://portfolio.lean6.org/projects.html) · Streamlit app (demo + capped live mode) |
| **Case study** | [docs/case-study.md](docs/case-study.md) |
| **PRD** | [docs/prd.md](docs/prd.md) |

Labels: Defects, Overproduction, Waiting, Non-utilized talent, Transportation, Inventory, Motion, Extra-processing, Value-adding.

## How it works

- `classifier.py`: label definitions, prompts (v1, v2) and the `submit_labels` tool schema. v2 also returns a runner-up label.
- `data/make_process_maps.py`: five invented process maps (57 steps) with an answer key. Two maps are held out and were written before any prompt tuning.
- `evaluate.py`: exact-match scoring against the key, accuracy by confidence level, and every miss.
- `app.py`: Streamlit app with an editable Expert label column, override log, waste summary and Markdown/CSV export. Demo mode uses saved results; live mode allows 5 runs per session.

## Results (evaluation on invented process maps)

| Run | Exact match | Incl. a defensible second label | Misses flagged medium/low |
| --- | --- | --- | --- |
| v1, original 3 maps | 34 of 37 | 36 of 37 | 2 of 3 |
| v2, original 3 maps | 36 of 37 | 37 of 37 | 0 of 1 |
| v1, 2 held-out maps | 19 of 20 | 20 of 20 | 1 of 1 |
| v2, 2 held-out maps | 20 of 20 | 20 of 20 | none missed |

Single run per version on a small, fairly clear-cut test set; see the case study for what these numbers can and can't show.

## Run it

```bash
pip install -r requirements.txt
# put ANTHROPIC_API_KEY = "..." in .streamlit/secrets.toml (git-ignored)
python data/make_process_maps.py
python evaluate.py v2            # or: python evaluate.py v2 holdout
streamlit run app.py
```
