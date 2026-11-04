"""Validate every run of the final evaluation before it is reported.

    python scripts/final_check.py runs/babyai/final

For every run directory under the root (any folder with summary.json) it checks:
  - every task id requested has a row in examples.jsonl;
  - every agent step has a trace record and no model call failed (llm_ok);
  - the run recorded its provenance (harness commit, Ollama version, model digest).
For every model it also checks that baseline and harness runs share the Ollama version
and the model digest, and lists the harness commits used. Exit status 1 if any check
fails; the failing runs must be redone before their numbers are used.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path


def check_run(d):
    problems = []
    s = json.loads((d / "summary.json").read_text())
    ex = [json.loads(l) for l in (d / "examples.jsonl").read_text().splitlines() if l.strip()]
    tr = [json.loads(l) for l in (d / "trace.jsonl").read_text().splitlines() if l.strip()]
    ids = s.get("ids", [])
    if sorted(e["id"] for e in ex) != sorted(ids):
        problems.append(f"tasks: {len(ex)} rows for {len(ids)} ids")
    steps = sum(e["steps"] for e in ex)
    if len(tr) != steps:
        problems.append(f"trace: {len(tr)} records for {steps} steps")
    failed = sum(not t.get("llm_ok", True) for t in tr)
    if failed:
        problems.append(f"{failed} failed model calls")
    p = s.get("provenance") or {}
    for k in ("harness_commit", "ollama_version", "model_digest"):
        if not p.get(k):
            problems.append(f"provenance: no {k}")
    return problems, p


def main(root):
    root = Path(root)
    runs = sorted(p.parent for p in root.rglob("summary.json"))
    bad, prov = 0, defaultdict(list)
    for d in runs:
        problems, p = check_run(d)
        model = d.parent.name
        prov[(d.parent.parent.name, model)].append((d.name, p))
        if problems:
            bad += 1
            print(f"FAIL {d.relative_to(root)}: " + "; ".join(problems))
    print(f"\n{len(runs)} runs checked, {bad} with problems.\n")
    for (part, model), items in sorted(prov.items()):
        ollama = {p.get("ollama_version") for _, p in items}
        digest = {p.get("model_digest") for _, p in items}
        commits = sorted({p.get("harness_commit") for _, p in items})
        flag = "" if len(ollama) == 1 and len(digest) == 1 else "   <-- MISMATCH"
        print(f"{part}/{model}: {len(items)} runs, ollama {sorted(ollama)}, digest {sorted(digest)}, "
              f"harness {commits}{flag}")
        if flag:
            bad += 1
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1])
