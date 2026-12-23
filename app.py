"""Lean Waste Analyzer: current state → waste → future state, with an expert deciding.

Paste steps or upload a file (text, Word, PDF or a picture of a process map).
The app draws the current-state flow, labels the waste in every step, and
proposes a future state. The expert overrides labels and accepts or rejects
every proposed change; the future-state flow is built from accepted changes only.
Demo mode uses saved results (no API calls). Live mode is capped per session.
Run locally:  streamlit run app.py
"""
import html
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from classifier import LABELS, classify, format_steps
from process import (MAX_TEXT_CHARS, WASTE_COLORS, apply_changes, extract, guardrails, handoffs, mermaid,
                     propose_future_state, read_upload, swimlane_svg)

DISCLAIMER = ("Independent portfolio project built with synthetic data. "
              "Not affiliated with or endorsed by any employer or client.")
LIVE_CAP = 5
HERE = Path(__file__).parent
ACTION_WORD = {"keep": "Keep", "remove": "Remove", "simplify": "Simplify", "automate": "Automate",
               "combine": "Combine", "move": "Move to another role"}

from site_header import site_header  # noqa: E402

st.set_page_config(page_title="Lean Waste Analyzer", page_icon=str(Path(__file__).parent / "static" / "favicon.png"), layout="wide")


@st.cache_data
def load_demo():
    res = json.loads((HERE / "data/pipeline_v3.json").read_text())["results"]
    keep = ["checkin", "invoice", "onboarding", "purchase-request-map", "vendor-setup-sop"]
    out = []
    for k in keep:
        r = next(x for x in res if x["id"] == k)
        name = {"purchase-request-map": "Equipment purchase request (uploaded picture)",
                "vendor-setup-sop": "New vendor setup (uploaded PDF)"}.get(k, r["name"])
        out.append({**r, "name": name})
    return out


def show_flow(svg: str, key: str):
    """Horizontal swimlane drawn as SVG (all step text XML-escaped, no script), shown in a
    sandboxed frame that scrolls sideways on narrow screens."""
    import re
    h = int(float(re.search(r'height="([\d.]+)"', svg).group(1)))
    page = ('<html><body style="margin:0;background:transparent">'
            f'<div style="overflow-x:auto;padding-bottom:4px">{svg}</div></body></html>')
    if hasattr(st, "iframe"):
        st.iframe(page, height=h + 34)
    else:  # older Streamlit
        import streamlit.components.v1 as components
        components.html(page, height=h + 34, scrolling=True)
    st.download_button("Download diagram (SVG)", svg, file_name=f"{key}.svg", mime="image/svg+xml", key=f"svg-{key}")


def legend():
    chips = "".join(f'<span style="background:{c};color:#081026;padding:2px 8px;border-radius:4px;margin:0 6px 6px 0;'
                    f'display:inline-block;font-size:12px">{w}</span>' for w, c in WASTE_COLORS.items())
    st.markdown(chips, unsafe_allow_html=True)


def run(key: str, steps: list, ai_labels: list, proposal: dict | None, source_preview=None, live=False):
    ss = st.session_state
    got = {l["n"]: l for l in ai_labels}

    # ---- 1. current state ----
    st.header("1 · Current state")
    if source_preview:
        source_preview()
    st.caption(f"{len(steps)} steps, {handoffs(steps)} hand-offs between people. "
               "Read left to right; dashed lines are hand-offs between roles. Colors show the waste in each step.")
    flow_slot = st.container()

    # ---- 2. waste analysis (expert can override) ----
    df = pd.DataFrame([{"#": s["n"], "Step": s["text"], "Role": s.get("role", ""),
                        "AI label": got.get(s["n"], {}).get("label", ""),
                        "Confidence": got.get(s["n"], {}).get("confidence", ""),
                        "Runner-up": got.get(s["n"], {}).get("runner_up", ""),
                        "Expert label": got.get(s["n"], {}).get("label", "Value-adding"), "Expert note": "",
                        "Rationale": got.get(s["n"], {}).get("rationale", ""),
                        "Countermeasure": got.get(s["n"], {}).get("countermeasure", "")} for s in steps])
    st.header("2 · Waste analysis")
    flagged = (df["Confidence"] != "high").sum()
    st.markdown(f"{flagged} label{'s are' if flagged != 1 else ' is'} medium or low confidence: check those first. "
                "Change **Expert label** to override; every change is logged.")
    edited = st.data_editor(
        df, key=f"ed-{key}", hide_index=True, width="stretch",
        disabled=["#", "Step", "Role", "AI label", "Confidence", "Runner-up", "Rationale", "Countermeasure"],
        column_config={"Step": st.column_config.TextColumn(width="large"),
                       "Expert label": st.column_config.SelectboxColumn(options=LABELS, required=True),
                       "Rationale": st.column_config.TextColumn(width="large"),
                       "Countermeasure": st.column_config.TextColumn(width="large")})
    labels = dict(zip(edited["#"], edited["Expert label"]))
    over = edited[edited["Expert label"] != edited["AI label"]]
    with flow_slot:
        legend()
        show_flow(swimlane_svg(steps, labels), f"current-state-{key}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Value-adding steps", f"{sum(l == 'Value-adding' for l in labels.values())} of {len(steps)}")
    c2.metric("Steps with waste", sum(l != "Value-adding" for l in labels.values()))
    c3.metric("Label overrides", len(over))
    if not over.empty:
        st.dataframe(over[["#", "AI label", "Expert label", "Expert note"]], hide_index=True, width="stretch")

    # ---- 3. future state ----
    st.header("3 · Future state")
    if live:
        if st.button("Propose future state", type="primary", key=f"fs-{key}"):
            if ss.calls >= LIVE_CAP:
                st.warning("You've used this session's live runs.")
            else:
                try:
                    import anthropic
                    with st.spinner("Designing the future state..."):
                        p = propose_future_state(anthropic.Anthropic(api_key=ss.key), steps, labels, version="v2")
                        p.pop("_usage", None)
                    ss.live["proposal"] = p
                    ss.calls += 1
                    st.rerun()
                except Exception:
                    st.error("The AI service didn't respond. Please try again, or use demo mode.")
        st.caption("Uses your expert labels, including any overrides.")
        proposal = ss.live.get("proposal")
    if not proposal:
        return
    st.markdown(f"_{proposal.get('summary', '')}_")
    g = guardrails(steps, labels, proposal)
    problems = []
    if g["value_adding_removed"]:
        problems.append(f"removes value-adding step(s) {g['value_adding_removed']}")
    if g["change_not_tied_to_its_waste"]:
        problems.append(f"change(s) not tied to the step's own waste: {g['change_not_tied_to_its_waste']}")
    if g["replaced_step_also_changed"]:
        problems.append(f"step(s) {g['replaced_step_also_changed']} are changed AND replaced by a new step: accept only one")
    if g["change_without_new_wording"]:
        problems.append(f"change(s) with no new wording: {g['change_without_new_wording']}")
    if problems:
        st.warning("Guardrail checks flagged: " + "; ".join(problems) + ".")
    else:
        st.success("Guardrail checks passed: no value-adding step removed, every change tied to its waste.")
    st.markdown("Accept or reject each proposed change. The future-state flow uses accepted changes only.")

    accepted = set()
    by_n = {s["n"]: s for s in steps}
    for c in sorted(proposal.get("changes", []), key=lambda c: c["n"]):
        if c["action"] == "keep":
            continue
        s = by_n.get(c["n"], {"text": ""})
        flag = " ⚠️" if c["n"] in g["replaced_step_also_changed"] + g["value_adding_removed"] else ""
        a, b = st.columns([4, 1.3])
        a.markdown(f"**Step {c['n']} · {ACTION_WORD[c['action']]}**{flag} · _{c.get('waste_addressed', '')}_  \n"
                   f"<span style='opacity:.7'>{s['text']}</span>"
                   + (f"  \n→ {c['new_text']}" if c.get("new_text") else "")
                   + (f" (combined into step {c['combine_with']})" if c.get("combine_with") else "")
                   + f"  \n<span style='opacity:.7;font-size:13px'>{c['rationale']}</span>", unsafe_allow_html=True)
        if b.radio("Decision", ["Undecided", "Accept", "Reject"], key=f"{key}-c{c['n']}",
                   label_visibility="collapsed") == "Accept":
            accepted.add(("c", c["n"]))
    for i, ns in enumerate(proposal.get("new_steps", [])):
        a, b = st.columns([4, 1.3])
        a.markdown(f"**New step after {ns['after_n']} · {ns['role']}**  \n→ {ns['text']}  \n"
                   f"<span style='opacity:.7;font-size:13px'>Replaces step(s) {ns['replaces']}. {ns['rationale']}</span>",
                   unsafe_allow_html=True)
        if b.radio("Decision", ["Undecided", "Accept", "Reject"], key=f"{key}-a{i}",
                   label_visibility="collapsed") == "Accept":
            accepted.add(("a", i))

    fut = apply_changes(steps, proposal, accepted)
    total = sum(c["action"] != "keep" for c in proposal.get("changes", [])) + len(proposal.get("new_steps", []))
    k1, k2, k3 = st.columns(3)
    k1.metric("Steps", len(fut), delta=len(fut) - len(steps), delta_color="inverse")
    k2.metric("Hand-offs between people", handoffs(fut), delta=handoffs(fut) - handoffs(steps), delta_color="inverse")
    k3.metric("Changes accepted", f"{len(accepted)} of {total}")
    st.caption("Blue: changed · Teal: new · Grey: unchanged · Dashed line: hand-off between roles. "
               "Rejected or undecided changes leave the current step as it is.")
    show_flow(swimlane_svg(fut, future=True), f"future-state-{key}")

    md = ["# Lean waste analysis", "", f"> {DISCLAIMER}", "", "## Current state", "",
          "| # | Role | Step | Waste (expert) |", "| --- | --- | --- | --- |"]
    md += [f"| {s['n']} | {s.get('role', '')} | {s['text']} | {labels[s['n']]} |" for s in steps]
    if not over.empty:
        md += ["", "## Label overrides", ""] + [f"- Step {r['#']}: {r['AI label']} → {r['Expert label']}. {r['Expert note']}"
                                                for _, r in over.iterrows()]
    md += ["", "## Future state (accepted changes only)", "", "| # | Role | Step | Change |", "| --- | --- | --- | --- |"]
    md += [f"| {i + 1} | {s['role']} | {s['text']} | {s['status']} |" for i, s in enumerate(fut)]
    md += ["", "## Diagrams (Mermaid)", "", "```mermaid", mermaid(steps, labels), "```", "", "```mermaid",
           mermaid(fut, future=True), "```"]
    d1, d2 = st.columns(2)
    d1.download_button("Download analysis (Markdown)", "\n".join(md), file_name="lean-waste-analysis.md")
    d2.download_button("Download labels (CSV)", edited.to_csv(index=False), file_name="lean-waste-labels.csv")


# ---------- layout ----------
site_header()
st.caption(DISCLAIMER)
st.title("Lean Waste Analyzer")
st.write("Paste the steps of a current-state process, or upload a document or a picture of the process map. "
         "The app draws the flow, finds the waste in each step and proposes a future state. "
         "You decide: override any label and accept or reject every change.")

mode = st.radio("Mode", ["Demo: example processes", "Live: analyze your own process"], index=1,
                horizontal=True, label_visibility="collapsed")

if mode.startswith("Demo"):
    demo = load_demo()
    pick = st.selectbox("Example (invented)", [d["name"] for d in demo])
    d = next(x for x in demo if x["name"] == pick)
    st.caption("Saved results; no AI call. Two examples were uploaded as files: a picture of a swimlane map and a PDF procedure.")

    def preview(d=d):
        f = {"purchase-request-map": "purchase-request-map.png", "vendor-setup-sop": "vendor-setup-sop.pdf"}.get(d["id"])
        if f and f.endswith(".png"):
            with st.expander("Uploaded picture"):
                st.image(str(HERE / "data/samples" / f))
        elif f:
            with st.expander("Uploaded PDF"):
                st.download_button("Open the sample PDF", (HERE / "data/samples" / f).read_bytes(), file_name=f)
    run(d["id"], d["extract"]["steps"], d["labels"], d["future"], source_preview=preview)
else:
    ss = st.session_state
    ss.setdefault("calls", 0)
    try:
        ss.key = st.secrets.get("ANTHROPIC_API_KEY")
    except Exception:
        ss.key = None
    if not ss.key:
        st.info("Live mode is not configured here. Try the demo mode above.")
        st.stop()
    tab1, tab2 = st.tabs(["Paste steps", "Upload a file"])
    with tab1:
        example = "\n".join(s["text"] for s in load_demo()[1]["extract"]["steps"][:7])
        text = st.text_area(f"One step per line, or a description (up to {MAX_TEXT_CHARS:,} characters)", example,
                            height=200, max_chars=MAX_TEXT_CHARS)
    with tab2:
        up = st.file_uploader("Text, Word, PDF or a picture of a process map (up to 5 MB)",
                              type=["txt", "csv", "docx", "pdf", "png", "jpg", "jpeg", "webp"])
    st.caption("If a file is uploaded, it is used instead of the pasted text. Please use invented or "
               "non-confidential processes only.")
    if st.button("Analyze current state", type="primary"):
        if ss.calls >= LIVE_CAP:
            st.warning("You've used this session's live runs. Demo mode still has five full examples.")
        else:
            try:
                import anthropic
                block = read_upload(up.name, up.getvalue()) if up else {"type": "text", "text": text}
                client = anthropic.Anthropic(api_key=ss.key)
                with st.spinner("Reading the process..."):
                    ex = extract(client, block)
                if not ex["steps"]:
                    st.warning(ex.get("note") or "No process steps found in that input.")
                else:
                    with st.spinner("Finding the waste..."):
                        cl = classify(client, format_steps(ex["steps"]), version="v2")
                    ss.live = {"steps": ex["steps"], "labels": cl["steps"], "proposal": None,
                               "image": up.getvalue() if up and up.type.startswith("image") else None}
                    ss.calls += 1
            except ValueError as e:
                st.error(str(e))
            except Exception:
                st.error("The AI service didn't respond. Please try again, or use demo mode.")
    st.caption(f"Live runs used this session: {ss.calls} of {LIVE_CAP}.")
    if ss.get("live"):
        img = ss.live.get("image")
        run(f"live{ss.calls}", ss.live["steps"], ss.live["labels"], None, live=True,
            source_preview=(lambda: st.expander("Uploaded picture").image(img)) if img else None)

p = HERE / "docs/evaluation.json"
if p.exists():
    ev = json.loads(p.read_text())
    with st.expander("How well does it work? (evaluation on invented processes)"):
        st.markdown("**Waste labels** (exact match against an answer key)")
        st.table([{"Run": r["run"], "Exact match": f"{r['exact']} of {r['steps']}",
                   "Incl. a defensible 2nd label": f"{r['acceptable']} of {r['steps']}"} for r in ev["runs"]])
        if ev.get("pipeline"):
            st.markdown("**Full pipeline** (rule-based checks on 7 inputs: 5 text maps, 1 picture, 1 PDF)")
            st.table(ev["pipeline"])
st.divider()
st.caption(DISCLAIMER + " Built by Topaz Montague · [Portfolio](https://portfolio.lean6.org)")
