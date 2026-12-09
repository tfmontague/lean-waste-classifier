"""Score the classifier against the answer key (exact match, no judge model).

Reports exact-match accuracy on the primary label, accuracy counting a
defensible second label, accuracy by confidence level, and every miss.
Usage: python evaluate.py v1 [holdout]
"""
import json
import sys
from collections import Counter
from pathlib import Path

import anthropic

from classifier import classify, format_steps
from keys import api_key

HERE = Path(__file__).parent


def main(version, holdout):
    maps = [m for m in json.loads((HERE / "data/process_maps.json").read_text())["maps"] if m["heldout"] == holdout]
    client = anthropic.Anthropic(api_key=api_key())
    runs, n = [], Counter()
    conf = {c: [0, 0] for c in ("high", "medium", "low")}
    confusion = Counter()
    for m in maps:
        r = classify(client, format_steps(m["steps"]), version=version)
        print(m["name"], r["_usage"])
        got = {s["n"]: s for s in r["steps"]}
        detail = []
        for st in m["steps"]:
            g = got.get(st["n"], {})
            exact = g.get("label") == st["label"]
            ok = exact or g.get("label") in st["also_ok"]
            n["steps"] += 1; n["exact"] += exact; n["acceptable"] += ok
            c = g.get("confidence", "low"); conf[c][0] += exact; conf[c][1] += 1
            if not exact:
                confusion[(st["label"], g.get("label"))] += 1
            detail.append({"n": st["n"], "text": st["text"], "expected": st["label"], "also_ok": st["also_ok"],
                           "got": g.get("label"), "runner_up": g.get("runner_up"), "confidence": c, "exact": exact, "acceptable": ok,
                           "rationale": g.get("rationale")})
        runs.append({"map": m["name"], "result": r, "detail": detail})
    flagged = sum(d["confidence"] != "high" for r in runs for d in r["detail"])
    misses = [d for r in runs for d in r["detail"] if not d["exact"]]
    tot = {"flagged_for_review": flagged, "misses_flagged": sum(d["confidence"] != "high" for d in misses),
           "misses": len(misses), "steps": n["steps"], "exact": n["exact"], "acceptable": n["acceptable"],
           "exact_rate": round(n["exact"] / n["steps"], 3),
           "by_confidence": {k: {"correct": v[0], "total": v[1]} for k, v in conf.items()},
           "confusions": [{"expected": a, "got": b, "count": c} for (a, b), c in confusion.most_common()]}
    out = HERE / "data" / f"eval_{version}{'_holdout' if holdout else ''}.json"
    out.write_text(json.dumps({"version": version, "holdout": holdout, "totals": tot, "runs": runs}, indent=1))
    print(json.dumps({k: v for k, v in tot.items() if k != "confusions"}))
    for run in runs:
        for d in run["detail"]:
            if not d["exact"]:
                print(f"  MISS {run['map'][:12]} #{d['n']} expected {d['expected']} got {d['got']} ({d['confidence']})"
                      f"{' [acceptable]' if d['acceptable'] else ''} | {d['text'][:70]}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "v1", "holdout" in sys.argv)
