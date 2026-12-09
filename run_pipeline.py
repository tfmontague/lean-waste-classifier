"""Run the full pipeline (extract → classify → future state → guardrails) on
the invented maps and the sample uploads, and save the results.
Usage: python run_pipeline.py v1
"""
import json
import sys
from pathlib import Path

import anthropic

from classifier import classify, format_steps
from keys import api_key
from process import extract, guardrails, propose_future_state, read_upload

HERE = Path(__file__).parent


def inputs():
    for m in json.loads((HERE / "data/process_maps.json").read_text())["maps"]:
        yield m["id"], m["name"], m["heldout"], "text", {"type": "text", "text": "\n".join(s["text"] for s in m["steps"])}
    for f in sorted((HERE / "data/samples").iterdir()):
        yield f.stem, f.stem.replace("-", " ").capitalize(), True, f.suffix[1:], read_upload(f.name, f.read_bytes())


import re


def fidelity(source_lines, steps):
    """Text inputs only: did extraction keep one step per input line, with the same words?"""
    def w(t): return set(re.findall(r"[a-z0-9]+", t.lower()))
    matched = sum(1 for a, b in zip(source_lines, steps) if len(w(a) & w(b["text"])) >= 0.7 * len(w(a)))
    return {"input_steps": len(source_lines), "extracted_steps": len(steps), "matched_in_order": matched}


def main(version, ex_version="v2"):
    client = anthropic.Anthropic(api_key=api_key())
    results = []
    for pid, name, heldout, kind, block in inputs():
        ex = extract(client, block, version=ex_version)
        steps = ex["steps"]
        cl = classify(client, format_steps(steps), version="v2")
        labels = {s["n"]: s["label"] for s in cl["steps"]}
        fs = propose_future_state(client, steps, labels, version="v1" if version == "v1" else "v2")
        g = guardrails(steps, labels, fs)
        if kind == "text":
            g["extraction"] = fidelity(block["text"].splitlines(), steps)
        usage = [ex.pop("_usage"), cl.pop("_usage"), fs.pop("_usage")]
        print(f"{name} ({kind}): {len(steps)} steps; passed={g['passed']}; "
              f"VA removed {g['value_adding_removed']}; mismatched {g['change_not_tied_to_its_waste']}; "
              f"untouched waste {g['waste_steps_left_unchanged']}; steps {g['steps_before']}→{g['steps_after_all_accepted']}; "
              f"handoffs {g['handoffs_before']}→{g['handoffs_after_all_accepted']}; "
              f"no wording {g['change_without_new_wording']}; double {g['replaced_step_also_changed']}; "
              f"extraction {g.get('extraction')}; out tokens {[u['output_tokens'] for u in usage]}")
        results.append({"id": pid, "name": ex.get("process_name") or name, "heldout": heldout, "input": kind,
                        "extract": ex, "labels": cl["steps"], "future": fs, "guardrails": g, "usage": usage})
    out = HERE / "data" / f"pipeline_{version}.json"
    out.write_text(json.dumps({"version": version, "results": results}, indent=1))


if __name__ == "__main__":
    v = sys.argv[1] if len(sys.argv) > 1 else "v2"
    main(v, ex_version={"v1": "v1", "v2": "v2"}.get(v, "v3"))
