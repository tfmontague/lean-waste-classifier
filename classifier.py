"""Lean Waste Classifier: labels, prompts and the model call.

Each process step gets one label (one of the 8 Lean wastes or Value-adding),
a confidence, a rationale and a countermeasure. A Lean expert accepts or
overrides every label. Output comes through a tool call, so it is structured.
"""
from __future__ import annotations

import json

LIVE_MODEL = "claude-haiku-5-5"
MAX_INPUT_CHARS = 4000
MAX_TOKENS = 4000

LABELS = ["Defects", "Overproduction", "Waiting", "Non-utilized talent", "Transportation",
          "Inventory", "Motion", "Extra-processing", "Value-adding"]

PROMPTS = {
    "v1": """You are a Lean Six Sigma assistant. A process improvement expert will review
your work, accepting or overriding each label.

Classify each process step with exactly one label:
- Defects: errors, rework, corrections, returns.
- Overproduction: making more, or earlier, than the next step needs.
- Waiting: people or work idle, waiting for the next step.
- Non-utilized talent: people's skills or ideas not used.
- Transportation: moving materials, documents or information between places.
- Inventory: work, materials or information piling up beyond what's needed now.
- Motion: unnecessary movement of people (walking, searching, reaching).
- Extra-processing: more work than the customer needs (re-keying, extra
  approvals, duplicate data entry).
- Value-adding: a step the customer would pay for, done right the first time.

For each step give the label, a confidence (high, medium or low), a one-sentence
rationale that cites the words in the step, and one practical countermeasure
(for Value-adding steps, say how to protect or improve it).
Use low confidence when two labels are plausible. Call submit_labels once.""",
    # v2: v1 never used "low" and gave a wrong label "high" confidence (evaluation),
    # so experts couldn't tell which labels to check first.
    "v2": """You are a Lean Six Sigma assistant. A process improvement expert will review
your work, accepting or overriding each label. Your confidence tells the expert
which labels to check first, so it must be honest.

Classify each process step with exactly one label:
- Defects: errors, rework, corrections, returns.
- Overproduction: making more, or earlier, than the next step needs.
- Waiting: people or work idle, waiting for the next step.
- Non-utilized talent: people's skills or ideas not used.
- Transportation: moving materials, documents or information between places.
- Inventory: work, materials or information piling up beyond what's needed now.
- Motion: unnecessary movement of people (walking, searching, reaching).
- Extra-processing: more work than the customer needs (re-keying, extra
  approvals, duplicate data entry).
- Value-adding: a step the customer would pay for, done right the first time.

Commonly confused pairs: Inventory (items piling up) vs Waiting (people or time
idle) vs Overproduction (making more than needed); Transportation (moving
things) vs Motion (people moving); Extra-processing (doing more than needed) vs
Defects (fixing something done wrong).

For each step:
1. Pick the best label and name the runner-up label.
2. Confidence: high only if the runner-up clearly does not fit; medium if the
   runner-up is a stretch; low if a Lean expert could reasonably choose it.
3. A one-sentence rationale citing the words in the step.
4. One practical countermeasure (for Value-adding steps, how to protect or
   improve it).
Call submit_labels once.""",
}

TOOL = {
    "name": "submit_labels",
    "description": "Return one label per process step, in order.",
    "input_schema": {
        "type": "object",
        "properties": {
            "steps": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "n": {"type": "integer", "description": "Step number as given"},
                        "label": {"type": "string", "enum": LABELS},
                        "runner_up": {"type": "string", "enum": LABELS, "description": "The second most likely label"},
                        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
                        "rationale": {"type": "string"},
                        "countermeasure": {"type": "string"},
                    },
                    "required": ["n", "label", "confidence", "rationale", "countermeasure"],
                },
            }
        },
        "required": ["steps"],
    },
}


def format_steps(steps: list) -> str:
    return "\n".join(f"{s['n']}. {s['text']}" for s in steps)


def classify(client, text: str, version: str = "v1", model: str = LIVE_MODEL, attempts: int = 2) -> dict:
    """One call; retried once if the tool output comes back malformed."""
    for attempt in range(attempts):
        resp = client.messages.create(
            model=model, max_tokens=MAX_TOKENS, system=PROMPTS[version],
            tools=[TOOL], tool_choice={"type": "tool", "name": "submit_labels"},
            messages=[{"role": "user", "content": f"Process steps:\n\n{text[:MAX_INPUT_CHARS]}"}],
        )
        out = next(b for b in resp.content if b.type == "tool_use").input
        try:
            if isinstance(out.get("steps"), str):  # occasionally returned as a JSON string
                out["steps"] = json.loads(out["steps"])
            if not isinstance(out.get("steps"), list):
                raise ValueError("no steps")
        except (ValueError, json.JSONDecodeError):
            if attempt == attempts - 1:
                raise
            continue
        out["_usage"] = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens,
                         "stop_reason": resp.stop_reason, "attempts": attempt + 1}
        return out
