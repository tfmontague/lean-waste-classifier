"""Current state → waste analysis → future state.

1. extract(): turns pasted text, a .txt/.csv/.docx file, a PDF or an image of a
   process map into ordered steps with the role doing each one.
2. classifier.classify(): labels each step's waste (unchanged from v2).
3. propose_future_state(): proposes a change per step (keep, remove, simplify,
   automate, combine, move) plus a few new steps, each tied to the waste it
   removes. The expert accepts or rejects every change.
4. apply_changes(): builds the future state from the ACCEPTED changes only.
5. guardrails(): rule-based checks on the proposal (no judge model).
6. mermaid(): draws either state as a swimlane-style flowchart.
"""
from __future__ import annotations

import base64
import io
import json

from classifier import LABELS, LIVE_MODEL

MAX_TEXT_CHARS = 4000
MAX_FILE_BYTES = 5_000_000
ACTIONS = ["keep", "remove", "simplify", "automate", "combine", "move"]
WASTE_COLORS = {
    # Light tints of the portfolio palette (#0F9ED5, #918EF4, #2EC4B6, #6F9CEB, #306BAC); text stays navy on all of them.
    "Defects": "#CFEAF7", "Overproduction": "#DCDBFC", "Waiting": "#D3F3F0", "Non-utilized talent": "#E8E7FD",
    "Transportation": "#D6E4F5", "Inventory": "#C2E3F5", "Motion": "#E3EBFB", "Extra-processing": "#D9E6FB",
    "Value-adding": "#98B9F2",
}

# ---------- 1. extraction ----------
EXTRACT_PROMPTS = {}
EXTRACT_PROMPTS["v1"] = """You turn a description of a CURRENT-STATE business process into ordered
steps. The input may be text, a document or a picture of a process map.

Rules:
- Keep the process as it is today. Do not improve, merge, drop or add steps.
- One action per step, as a short sentence, using the input's own words where
  possible. Keep numbers and details that show waste (times, counts, error rates).
- role: who does the step (a job title, "Customer", "Supplier" or "System").
  Use the same name each time for the same role.
- kind: "decision" for a yes/no check or approval, otherwise "step".
- If the input is not a process, return no steps and explain in note.
Call submit_process once."""

# v2: v1 turned a 12-step onboarding list into 17 steps, inventing a check that
# wasn't in the input (pipeline run, Dec 9).
EXTRACT_PROMPTS["v2"] = """You turn a description of a CURRENT-STATE business process into ordered
steps. The input may be text, a document or a picture of a process map.

Rules:
- If the input is already a list of steps (one per line or numbered), return
  exactly one step per input step, in the same order, with the same wording.
  Do not split, merge, reorder or add steps.
- Otherwise, one action per step, as a short sentence, in the input's words.
- Never add a step that is not in the input. Keep numbers and details that
  show waste (times, counts, error rates).
- role: who does the step (a job title, "Customer", "Supplier" or "System"),
  using the same name each time for the same role.
- kind: "decision" for a yes/no check or approval, otherwise "step".
- If the input is not a process, return no steps and explain in note.
Call submit_process once."""
EXTRACT_PROMPT = EXTRACT_PROMPTS["v2"]

EXTRACT_TOOL = {
    "name": "submit_process",
    "description": "Return the current-state process steps in order.",
    "input_schema": {"type": "object", "properties": {
        "process_name": {"type": "string"},
        "steps": {"type": "array", "items": {"type": "object", "properties": {
            "text": {"type": "string"}, "role": {"type": "string"},
            "kind": {"type": "string", "enum": ["step", "decision"]}},
            "required": ["text", "role", "kind"]}},
        "note": {"type": "string", "description": "Anything unclear in the input"}},
        "required": ["process_name", "steps"]},
}


def read_upload(name: str, data: bytes) -> dict:
    """Return an Anthropic content block (or text) for an uploaded file."""
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("File is larger than 5 MB.")
    ext = name.lower().rsplit(".", 1)[-1]
    if ext in ("txt", "csv", "md"):
        return {"type": "text", "text": data.decode("utf-8", errors="replace")[:MAX_TEXT_CHARS]}
    if ext == "docx":
        import docx
        doc = docx.Document(io.BytesIO(data))
        lines = [p.text for p in doc.paragraphs if p.text.strip()]
        for t in doc.tables:
            lines += [" | ".join(c.text for c in row.cells) for row in t.rows]
        return {"type": "text", "text": "\n".join(lines)[:MAX_TEXT_CHARS]}
    b64 = base64.standard_b64encode(data).decode()
    if ext == "pdf":
        return {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": b64}}
    media = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "gif": "image/gif"}
    if ext in media:
        return {"type": "image", "source": {"type": "base64", "media_type": media[ext], "data": b64}}
    raise ValueError("Use a .txt, .csv, .docx, .pdf, .png, .jpg or .webp file.")


def _tool_call(client, system, tool, content, max_tokens, model=LIVE_MODEL, attempts=2):
    for attempt in range(attempts):
        resp = client.messages.create(
            model=model, max_tokens=max_tokens, system=system, tools=[tool],
            tool_choice={"type": "tool", "name": tool["name"]},
            messages=[{"role": "user", "content": content}])
        out = next(b for b in resp.content if b.type == "tool_use").input
        try:
            for k, v in list(out.items()):
                if isinstance(v, str) and v.strip()[:1] in "[{":
                    out[k] = json.loads(v)
            out["_usage"] = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens,
                             "stop_reason": resp.stop_reason}
            return out
        except json.JSONDecodeError:
            if attempt == attempts - 1:
                raise


ANNOTATE_PROMPT = """You get the steps of a current-state business process, numbered, in order.
Do not change, reorder or add steps. For each step number give:
- role: who does it (a job title, "Customer", "Supplier" or "System"), using the
  same name each time for the same role;
- kind: "decision" for a yes/no check or approval, otherwise "step".
Also give a short process_name. Call submit_roles once."""

ANNOTATE_TOOL = {
    "name": "submit_roles",
    "description": "Return a role and kind for every numbered step.",
    "input_schema": {"type": "object", "properties": {
        "process_name": {"type": "string"},
        "steps": {"type": "array", "items": {"type": "object", "properties": {
            "n": {"type": "integer"}, "role": {"type": "string"},
            "kind": {"type": "string", "enum": ["step", "decision"]}}, "required": ["n", "role", "kind"]}}},
        "required": ["process_name", "steps"]},
}


def split_list(text: str) -> list[str] | None:
    """If the text is already a list of steps (3+ lines), return the lines without numbering."""
    import re
    lines = [re.sub(r"^\s*(\d+[.)]|[-*•])\s*", "", l).strip() for l in text.splitlines()]
    lines = [l for l in lines if l]
    return lines if len(lines) >= 3 else None


def extract(client, block: dict, version: str = "v3") -> dict:
    """v3: a list of steps keeps its exact text and order; the model only adds roles.
    Prose, PDFs and images go through full extraction (prompt v2)."""
    lines = split_list(block["text"]) if block["type"] == "text" else None
    if version == "v3" and lines:
        numbered = "\n".join(f"{i + 1}. {l}" for i, l in enumerate(lines))
        out = _tool_call(client, ANNOTATE_PROMPT, ANNOTATE_TOOL, f"Steps:\n\n{numbered[:MAX_TEXT_CHARS]}", 2000)
        roles = {s["n"]: s for s in out.get("steps", [])}
        out["steps"] = [{"n": i + 1, "text": l, "role": roles.get(i + 1, {}).get("role", "Unassigned"),
                         "kind": roles.get(i + 1, {}).get("kind", "step")} for i, l in enumerate(lines)]
        out["mode"] = "list"
        return out
    return _extract_full(client, block, "v2" if version == "v3" else version)


def _extract_full(client, block: dict, version: str) -> dict:
    content = [block, {"type": "text", "text": "Extract the current-state process steps."}] \
        if block["type"] != "text" else f"Process description:\n\n{block['text'][:MAX_TEXT_CHARS]}"
    out = _tool_call(client, EXTRACT_PROMPTS[version], EXTRACT_TOOL, content, 3000)
    out["steps"] = [{"n": i + 1, **s} for i, s in enumerate(out.get("steps", []))]
    out["mode"] = "extracted"
    return out


# ---------- 3. future state ----------
FUTURE_PROMPTS = {
    "v1": """You are a Lean Six Sigma expert designing a FUTURE-STATE process. You get the
current-state steps with the role doing each one and its waste label. A process
improvement expert will accept or reject each of your changes.

For EVERY step, choose one action:
- keep: no change.
- remove: the step adds nothing once other changes are made.
- simplify: same purpose, less work (give the new wording).
- automate: a system does it instead of a person (role becomes "System").
- combine: merge into another step (give combine_with = that step's number,
  and put the merged wording on the step you combine into).
- move: a different role does it (give new_role).

Rules:
- Never remove or combine away a Value-adding step. You may simplify it.
- Every change other than keep must name the waste it removes, which must be
  that step's own waste label.
- Keep controls that protect safety, compliance or money (for example approval
  of large payments): simplify them instead of removing them.
- You may add up to 3 new steps (for example an automatic notification), each
  saying which current steps it replaces.
- Rationales: one sentence each, under 25 words.
Call submit_future_state once.""",
}
# v2: v1 left automate/simplify changes without new wording, and let new steps
# replace current steps that were also being changed (pipeline run, Dec 9).
FUTURE_PROMPTS["v2"] = FUTURE_PROMPTS["v1"].replace(
    "- Rationales: one sentence each",
    "- simplify, automate, move and combine always need new_text: the step as it\n"
    "  will read in the future state.\n"
    "- If a new step replaces current steps, mark each of those current steps\n"
    "  remove (waste addressed = its own label). Don't also change them another way.\n"
    "- Rationales: one sentence each")

FUTURE_TOOL = {
    "name": "submit_future_state",
    "description": "Return a proposed change for every current step, plus any new steps.",
    "input_schema": {"type": "object", "properties": {
        "changes": {"type": "array", "items": {"type": "object", "properties": {
            "n": {"type": "integer"}, "action": {"type": "string", "enum": ACTIONS},
            "new_text": {"type": "string", "description": "New wording (simplify, automate, move, or the step combined into)"},
            "new_role": {"type": "string"},
            "combine_with": {"type": "integer"},
            "waste_addressed": {"type": "string", "enum": LABELS + ["None"]},
            "rationale": {"type": "string"}},
            "required": ["n", "action", "waste_addressed", "rationale"]}},
        "new_steps": {"type": "array", "items": {"type": "object", "properties": {
            "after_n": {"type": "integer"}, "text": {"type": "string"}, "role": {"type": "string"},
            "replaces": {"type": "array", "items": {"type": "integer"}}, "rationale": {"type": "string"}},
            "required": ["after_n", "text", "role", "replaces", "rationale"]}},
        "summary": {"type": "string", "description": "Two sentences on the future state"}},
        "required": ["changes", "new_steps", "summary"]},
}


def propose_future_state(client, steps: list, labels: dict, version="v1") -> dict:
    lines = [f"{s['n']}. [{s.get('role', 'Unassigned')}] {s['text']}  (waste: {labels.get(s['n'], 'unknown')})"
             for s in steps]
    out = _tool_call(client, FUTURE_PROMPTS[version], FUTURE_TOOL,
                     "Current-state steps:\n\n" + "\n".join(lines), 5000)
    out.setdefault("new_steps", [])
    return out


# ---------- 4. apply accepted changes ----------
def apply_changes(steps: list, proposal: dict, accepted: set) -> list:
    """accepted holds change keys: ('c', n) for step changes, ('a', i) for new steps.
    A rejected change leaves the current step as it is."""
    ch = {c["n"]: c for c in proposal.get("changes", [])}
    merged_into = {}
    for n, c in ch.items():
        if ("c", n) in accepted and c["action"] == "combine" and c.get("combine_with"):
            merged_into[c["combine_with"]] = c
    out = []
    for s in steps:
        c = ch.get(s["n"])
        st = {"text": s["text"], "role": s.get("role", ""), "kind": s.get("kind", "step"), "from": [s["n"]],
              "status": "kept"}
        if c and ("c", s["n"]) in accepted and c["action"] != "keep":
            a = c["action"]
            if a in ("remove", "combine"):
                st = None
            else:
                st.update(text=c.get("new_text") or s["text"], status=a,
                          role="System" if a == "automate" else (c.get("new_role") or st["role"]))
        if st and s["n"] in merged_into:
            m = merged_into[s["n"]]
            st["from"].append(m["n"])
            if m.get("new_text"):
                st["text"] = m["new_text"]
            if st["status"] == "kept":
                st["status"] = "combine"
        if st:
            out.append(st)
        for i, a in enumerate(proposal.get("new_steps", [])):
            if a.get("after_n") == s["n"] and ("a", i) in accepted:
                out.append({"text": a["text"], "role": a["role"], "kind": "step", "from": [], "status": "new"})
    return out


# ---------- 5. guardrails ----------
def handoffs(seq: list) -> int:
    """Hand-offs between people. Steps done by a system are skipped."""
    roles = [s.get("role", "") for s in seq if (s.get("role") or "").lower() != "system"]
    return sum(1 for a, b in zip(roles, roles[1:]) if a != b)


def guardrails(steps: list, labels: dict, proposal: dict) -> dict:
    ch = {c["n"]: c for c in proposal.get("changes", [])}
    va_removed = [n for n, c in ch.items() if labels.get(n) == "Value-adding" and c["action"] in ("remove", "combine")]
    mismatched = [n for n, c in ch.items() if c["action"] != "keep" and c.get("waste_addressed") != labels.get(n)]
    missing = [s["n"] for s in steps if s["n"] not in ch]
    waste_steps = [s["n"] for s in steps if labels.get(s["n"]) not in (None, "Value-adding")]
    untouched = [n for n in waste_steps if ch.get(n, {}).get("action", "keep") == "keep"]
    no_wording = [n for n, c in ch.items() if c["action"] in ("simplify", "automate", "move", "combine")
                  and not (c.get("new_text") or "").strip()]
    replaced = {r for a in proposal.get("new_steps", []) for r in a.get("replaces", [])}
    double = sorted(n for n in replaced if ch.get(n, {}).get("action") not in ("remove", None))
    all_ok = {("c", c["n"]) for c in proposal.get("changes", [])} | {("a", i) for i in range(len(proposal.get("new_steps", [])))}
    fut = apply_changes(steps, proposal, all_ok)
    return {
        "value_adding_removed": va_removed,
        "change_not_tied_to_its_waste": mismatched,
        "steps_without_a_decision": missing,
        "change_without_new_wording": no_wording,
        "replaced_step_also_changed": double,
        "waste_steps_left_unchanged": untouched,
        "new_steps": len(proposal.get("new_steps", [])),
        "steps_before": len(steps), "steps_after_all_accepted": len(fut),
        "handoffs_before": handoffs(steps), "handoffs_after_all_accepted": handoffs(fut),
        "passed": not (va_removed or mismatched or missing or no_wording or double),
    }


# ---------- 6. diagrams ----------
def _q(s: str, width: int = 30, limit: int = 95) -> str:
    s = s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + "…"
    words, line, lines = s.replace('"', "'").replace("#", "no.").split(), "", []
    for w in words:
        if len(line) + len(w) > width and line:
            lines.append(line); line = w
        else:
            line = f"{line} {w}".strip()
    lines.append(line)
    return "<br/>".join(lines)


def mermaid(seq: list, labels: dict | None = None, future: bool = False) -> str:
    """Swimlane-style flowchart: one subgraph per role, steps in order."""
    lines = ["flowchart TD"]
    roles = list(dict.fromkeys(s.get("role") or "Unassigned" for s in seq))
    ids = []
    for i, s in enumerate(seq):
        nid = f"s{i}"
        ids.append(nid)
    for r_i, role in enumerate(roles):
        lines.append(f'  subgraph L{r_i}["{_q(role, 40)}"]')
        for i, s in enumerate(seq):
            if (s.get("role") or "Unassigned") != role:
                continue
            num = s["n"] if "n" in s else i + 1
            txt = _q(f"{num}. {s['text']}")
            lines.append(f'    s{i}{{{{"{txt}"}}}}' if s.get("kind") == "decision" else f'    s{i}["{txt}"]')
        lines.append("  end")
    for a, b in zip(ids, ids[1:]):
        lines.append(f"  {a} --> {b}")
    for w, col in WASTE_COLORS.items():
        cls = w.replace(" ", "").replace("-", "")
        txtcol = "#081026"
        lines.append(f"  classDef {cls} fill:{col},stroke:#081026,color:{txtcol}")
    lines.append("  classDef kept fill:#E8ECF6,stroke:#8492B8,color:#081026")
    lines.append("  classDef changed fill:#DCDBFC,stroke:#918EF4,color:#081026")
    lines.append("  classDef added fill:#2EC4B6,stroke:#1A8F86,color:#081026")
    for i, s in enumerate(seq):
        if future:
            cls = {"kept": "kept", "new": "added"}.get(s.get("status"), "changed")
        else:
            cls = (labels or {}).get(s.get("n"), "")
            cls = cls.replace(" ", "").replace("-", "") if cls else ""
        if cls:
            lines.append(f"  class s{i} {cls}")
    return "\n".join(lines)


# ---------- 7. horizontal swimlane (SVG) ----------
STATUS_FILL = {"kept": "#E8ECF6", "new": "#2EC4B6"}   # anything else = changed
CHANGED_FILL = "#DCDBFC"


def _x(s: str) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def _wrap(text: str, width: int = 19, max_lines: int = 4) -> list[str]:
    words, lines, line = text.split(), [], ""
    for w in words:
        if line and len(line) + 1 + len(w) > width:
            lines.append(line); line = w
        else:
            line = f"{line} {w}".strip()
    lines.append(line)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: width - 1].rstrip() + "…"
    return lines


def swimlane_svg(seq: list, labels: dict | None = None, future: bool = False) -> str:
    """Roles as horizontal lanes, one column per step, read left to right.
    Current state: boxes colored by waste, waste named under each box.
    Future state: boxes colored by change (changed, new, unchanged)."""
    LANE_LABEL, PAD, COL, BW, BH, LANE_H = 150, 18, 170, 146, 86, 134
    roles = list(dict.fromkeys(s.get("role") or "Unassigned" for s in seq))
    W = LANE_LABEL + PAD * 2 + COL * len(seq) - (COL - BW)
    H = LANE_H * len(roles)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           f'font-family="Figtree, Helvetica, Arial, sans-serif" role="img" aria-label="Swimlane process map">',
           '<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#0F9ED5"/></marker></defs>',
           f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="12" fill="#fff" stroke="#E3E8F2"/>']
    for r, role in enumerate(roles):
        y = r * LANE_H
        if r % 2:
            out.append(f'<rect x="1" y="{y}" width="{W - 2}" height="{LANE_H}" fill="#F2F5FC"/>')
        if r:
            out.append(f'<line x1="1" y1="{y}" x2="{W - 1}" y2="{y}" stroke="#E3E8F2"/>')
        for k, ln in enumerate(_wrap(role.upper(), 17, 3)):
            out.append(f'<text x="14" y="{y + LANE_H / 2 + 4 + (k - 0.5 * (len(_wrap(role.upper(), 17, 3)) - 1)) * 14}" '
                       f'font-family="IBM Plex Mono, monospace" font-size="11" letter-spacing="1" fill="#306BAC">{_x(ln)}</text>')
    out.append(f'<line x1="{LANE_LABEL}" y1="1" x2="{LANE_LABEL}" y2="{H - 1}" stroke="#E3E8F2"/>')

    pos = []
    for i, s in enumerate(seq):
        lane = roles.index(s.get("role") or "Unassigned")
        x = LANE_LABEL + PAD + i * COL
        y = lane * LANE_H + (LANE_H - BH) / 2 - 8
        pos.append((x, y))
    # connectors first, so boxes sit on top
    for i in range(len(seq) - 1):
        (x1, y1), (x2, y2) = pos[i], pos[i + 1]
        a, b = (x1 + BW, y1 + BH / 2), (x2, y2 + BH / 2)
        if a[1] == b[1]:
            out.append(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0] - 1}" y2="{b[1]}" stroke="#0F9ED5" stroke-width="1.6" marker-end="url(#arr)"/>')
        else:
            xm = a[0] + (COL - BW) / 2
            out.append(f'<path d="M{a[0]},{a[1]} H{xm} V{b[1]} H{b[0] - 1}" fill="none" stroke="#0F9ED5" stroke-width="1.6" '
                       f'stroke-dasharray="4 3" marker-end="url(#arr)"/>')
    for i, s in enumerate(seq):
        x, y = pos[i]
        if future:
            st_ = s.get("status", "kept")
            fill = STATUS_FILL.get(st_, CHANGED_FILL)
            note = {"kept": "", "new": "new step"}.get(st_, st_)
            note_col = "#5B6785"
        else:
            lab = (labels or {}).get(s.get("n"), "")
            fill = WASTE_COLORS.get(lab, "#fff")
            note = lab
            note_col = "#0A6F96" if lab == "Waiting" else "#5B6785"
        stroke = "#5B6785"
        if s.get("kind") == "decision":
            c = 12
            out.append(f'<polygon points="{x + c},{y} {x + BW - c},{y} {x + BW},{y + BH / 2} {x + BW - c},{y + BH} '
                       f'{x + c},{y + BH} {x},{y + BH / 2}" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
        else:
            out.append(f'<rect x="{x}" y="{y}" width="{BW}" height="{BH}" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="1"/>')
        num = s["n"] if "n" in s and not future else i + 1
        lines = _wrap(f"{num}. {s['text']}", 23 if s.get("kind") != "decision" else 19, 5)
        top = y + BH / 2 - (len(lines) - 1) * 7 + 4
        out.append(f'<text text-anchor="middle" font-size="11.5" fill="#081026">' + "".join(
            f'<tspan x="{x + BW / 2}" y="{top + k * 14}">{_x(ln)}</tspan>' for k, ln in enumerate(lines)) + "</text>")
        if note:
            out.append(f'<text x="{x + BW / 2}" y="{y + BH + 15}" text-anchor="middle" font-family="IBM Plex Mono, monospace" '
                       f'font-size="10.5" fill="{note_col}">{_x(note)}</text>')
    out.append("</svg>")
    return "".join(out)
