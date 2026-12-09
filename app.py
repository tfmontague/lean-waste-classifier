"""Lean Waste Classifier: Streamlit demo.

Paste process steps; each is tagged with one of the 8 Lean wastes or
Value-adding, with a confidence, rationale and countermeasure. The expert
accepts or overrides every label; overrides are logged.
Demo mode uses saved results (no API calls). Live mode is capped per session.
Run locally:  streamlit run app.py
"""
import json
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from classifier import LABELS, MAX_INPUT_CHARS, classify, format_steps

DISCLAIMER = ("Independent portfolio project built with synthetic data. "
              "Not affiliated with or endorsed by any employer or client.")
LIVE_CAP = 5
HERE = Path(__file__).parent

st.set_page_config(page_title="Lean Waste Classifier", layout="wide")


@st.cache_data
def load_demo():
    maps = [m for m in json.loads((HERE / "data/process_maps.json").read_text())["maps"] if not m["heldout"]]
    runs = json.loads((HERE / "data/eval_v2.json").read_text())["runs"]
    return [{"name": m["name"], "steps": m["steps"], "result": r["result"]} for m, r in zip(maps, runs)]


def parse_steps(text):
    steps = []
    for line in text.splitlines():
        line = line.strip().lstrip("-*•").strip()
        if not line:
            continue
        head, _, rest = line.partition(".")
        txt = rest.strip() if head.strip().isdigit() and rest.strip() else line
        steps.append({"n": len(steps) + 1, "text": txt})
    return steps


def review(name, steps, result, key):
    got = {s["n"]: s for s in result["steps"]}
    df = pd.DataFrame([{
        "#": st_["n"], "Step": st_["text"],
        "AI label": got.get(st_["n"], {}).get("label", ""),
        "Confidence": got.get(st_["n"], {}).get("confidence", ""),
        "Runner-up": got.get(st_["n"], {}).get("runner_up", ""),
        "Expert label": got.get(st_["n"], {}).get("label", LABELS[-1]),
        "Expert note": "",
        "Rationale": got.get(st_["n"], {}).get("rationale", ""),
        "Countermeasure": got.get(st_["n"], {}).get("countermeasure", ""),
    } for st_ in steps])
    flagged = (df["Confidence"] != "high").sum()
    st.markdown(f"**{len(df)} steps labeled.** {flagged} {'is' if flagged == 1 else 'are'} medium or low "
                "confidence: check those first. Change **Expert label** to override; every change is logged.")
    edited = st.data_editor(
        df, key=f"ed-{key}", hide_index=True, width="stretch",
        disabled=["#", "Step", "AI label", "Confidence", "Runner-up", "Rationale", "Countermeasure"],
        column_config={
            "Step": st.column_config.TextColumn(width="large"),
            "Expert label": st.column_config.SelectboxColumn(options=LABELS, required=True),
            "Expert note": st.column_config.TextColumn(help="Why you overrode the label (optional)"),
            "Rationale": st.column_config.TextColumn(width="large"),
            "Countermeasure": st.column_config.TextColumn(width="large"),
        })
    over = edited[edited["Expert label"] != edited["AI label"]]

    c1, c2, c3 = st.columns(3)
    va = (edited["Expert label"] == "Value-adding").sum()
    c1.metric("Value-adding steps", f"{va} of {len(edited)}")
    c2.metric("Steps with waste", len(edited) - va)
    c3.metric("Expert overrides", len(over))

    left, right = st.columns([1, 1])
    with left:
        st.markdown("##### Waste by type (expert labels)")
        counts = edited["Expert label"].value_counts().reindex(LABELS, fill_value=0)
        st.bar_chart(counts[counts.index != "Value-adding"], color="#2EC4B6", horizontal=True)
    with right:
        st.markdown("##### Override log")
        if over.empty:
            st.caption("No overrides yet. Change an Expert label in the table to record one.")
        else:
            st.dataframe(over[["#", "AI label", "Expert label", "Expert note"]], hide_index=True, width="stretch")

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    md = [f"# Lean waste review: {name}", "", f"> {DISCLAIMER}", "", f"Reviewed {stamp}. "
          f"{va} of {len(edited)} steps value-adding; {len(over)} AI label(s) overridden by the expert.", "",
          "| # | Step | Label | Countermeasure |", "| --- | --- | --- | --- |"]
    md += [f"| {r['#']} | {r['Step']} | {r['Expert label']}{' (overridden)' if r['Expert label'] != r['AI label'] else ''} "
           f"| {r['Countermeasure']} |" for _, r in edited.iterrows()]
    if not over.empty:
        md += ["", "## Override log", "", "| # | AI label | Expert label | Note |", "| --- | --- | --- | --- |"]
        md += [f"| {r['#']} | {r['AI label']} | {r['Expert label']} | {r['Expert note']} |" for _, r in over.iterrows()]
    d1, d2 = st.columns(2)
    d1.download_button("Download summary (Markdown)", "\n".join(md), file_name="lean-waste-review.md")
    d2.download_button("Download all labels (CSV)", edited.to_csv(index=False), file_name="lean-waste-review.csv")


# ---------- layout ----------
st.caption(DISCLAIMER)
st.title("Lean Waste Classifier")
st.write("Paste the steps of a process map. Each step is tagged with one of the 8 Lean wastes or Value-adding, "
         "with a confidence, the reasoning and a countermeasure. The process improvement expert accepts or "
         "overrides every label.")

mode = st.radio("Mode", ["Demo: example process maps", "Live: classify your own steps"],
                horizontal=True, label_visibility="collapsed")

if mode.startswith("Demo"):
    demo = load_demo()
    pick = st.selectbox("Example process map (invented)", [d["name"] for d in demo])
    d = next(x for x in demo if x["name"] == pick)
    st.caption("Saved result from prompt v2; no AI call.")
    review(d["name"], d["steps"], d["result"], key=d["name"])
else:
    ss = st.session_state
    ss.setdefault("calls", 0)
    try:
        key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:
        key = None
    if not key:
        st.info("Live mode is not configured here. Try the demo mode above.")
        st.stop()
    example = format_steps(load_demo()[1]["steps"][:6])
    text = st.text_area(f"One step per line (up to {MAX_INPUT_CHARS:,} characters)", example, height=220,
                        max_chars=MAX_INPUT_CHARS)
    st.caption("Please use invented or non-confidential process steps only.")
    if st.button("Classify", type="primary"):
        steps = parse_steps(text)
        if not steps:
            st.warning("Add at least one step.")
        elif ss.calls >= LIVE_CAP:
            st.warning("You've used this session's live runs. Demo mode still has three full examples.")
        else:
            try:
                import anthropic
                with st.spinner("Classifying..."):
                    res = classify(anthropic.Anthropic(api_key=key), format_steps(steps), version="v2")
                    res.pop("_usage", None)
                ss.live = {"steps": steps, "result": res}
                ss.calls += 1
            except Exception:
                st.error("The AI service didn't respond. Please try again, or use demo mode.")
    st.caption(f"Live runs used this session: {ss.calls} of {LIVE_CAP}.")
    if ss.get("live"):
        review("Your process", ss.live["steps"], ss.live["result"], key=f"live{ss.calls}")

p = HERE / "docs/evaluation.json"
if p.exists():
    ev = json.loads(p.read_text())
    with st.expander("How well does it work? (evaluation on invented process maps)"):
        st.table([{"Run": r["run"], "Exact match": f"{r['exact']} of {r['steps']}",
                   "Incl. defensible 2nd label": f"{r['acceptable']} of {r['steps']}",
                   "Misses flagged medium/low": f"{r['misses_flagged']} of {r['misses']}"} for r in ev["runs"]])
        st.caption("The answer key has one label per step, plus a defensible second label where Lean experts could disagree. Small test set (57 steps); one run per version.")
st.divider()
st.caption(DISCLAIMER + " Built by Topaz Montague · [Portfolio](https://portfolio.lean6.org)")
