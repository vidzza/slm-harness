"""Compare runs of the same environment and tasks (e.g. baseline vs full).

    python scripts/compare.py runs/babyai/qwen2.5_7b/baseline runs/babyai/qwen2.5_7b/full

Prints a markdown table with AgentBoard's metrics (success, progress, grounding,
easy/hard) and the harness's own counts from trace.jsonl, then a per-task
comparison of progress between the first run and each other run. Refuses to
compare runs over different task ids.
"""
import collections
import json
import sys
from pathlib import Path


def load(run_dir):
    d = Path(run_dir)
    summary = json.loads((d / "summary.json").read_text())
    examples = {r["id"]: r for r in map(json.loads, (d / "examples.jsonl").read_text().splitlines())}
    trace = [json.loads(l) for l in (d / "trace.jsonl").read_text().splitlines()] \
        if (d / "trace.jsonl").exists() else []
    return summary, examples, trace


def fmt(v, pct=False):
    if v is None:
        return "—"
    return f"{100 * v:.1f}" if pct else (f"{v:.2f}" if isinstance(v, float) else str(v))


def main(dirs):
    runs = [load(d) for d in dirs]
    ids0 = runs[0][0]["ids"]
    for s, _, _ in runs[1:]:
        if s["ids"] != ids0 or s["env"] != runs[0][0]["env"]:
            sys.exit("NOT COMPARABLE: runs cover different environments or task ids.")

    names = [f"{s['model']} / {s['config']}" for s, _, _ in runs]
    s0 = runs[0][0]
    print(f"**{s0['env']}**, {s0['n']} tasks ({s0['n_easy']} easy, {s0['n_hard']} hard), "
          f"max {s0['settings']['run']['max_num_steps']} steps, temperature "
          f"{s0['settings']['llm']['temperature']}\n")
    print("| metric | " + " | ".join(names) + " |")
    print("|---|" + "---|" * len(names))
    rows = [("success rate (%)", "success_rate", True), ("progress rate (%)", "progress_rate", True),
            ("progress, easy (%)", "progress_rate_easy", True),
            ("progress, hard (%)", "progress_rate_hard", True),
            ("grounding accuracy (%)", "grounding_acc", True), ("mean steps", "mean_steps", False),
            ("LLM calls", "llm_calls", False)]
    for label, key, pct in rows:
        print(f"| {label} | " + " | ".join(fmt(s.get(key), pct) for s, _, _ in runs) + " |")

    def counts(trace):
        g = collections.Counter(x for t in trace for x in t["gates"])
        o = collections.Counter(t["outcome"] for t in trace)
        return g, o, sum(t["repeat_note"] for t in trace)
    print("| actions rejected before execution | " + " | ".join(
        str(sum(counts(t)[0].values())) for _, _, t in runs) + " |")
    print("| … then corrected by the model | " + " | ".join(
        str(counts(t)[1].get("recovered", 0)) for _, _, t in runs) + " |")
    print("| … still invalid after retries | " + " | ".join(
        str(counts(t)[1].get("unrecovered", 0)) for _, _, t in runs) + " |")
    print("| repeat notes (E) | " + " | ".join(str(counts(t)[2]) for _, _, t in runs) + " |")
    for (s, _, t), n in zip(runs, names):
        g = counts(t)[0]
        if g:
            print(f"\n{n} gates: " + ", ".join(f"`{k}` {v}" for k, v in g.most_common()))

    base = runs[0][1]
    for (s, ex, _), n in zip(runs[1:], names[1:]):
        better = sum(ex[i]["progress"] > base[i]["progress"] + 1e-9 for i in base)
        worse = sum(ex[i]["progress"] < base[i]["progress"] - 1e-9 for i in base)
        print(f"\nPer task, {n} vs {names[0]}: progress higher on {better}, lower on {worse}, "
              f"equal on {len(base) - better - worse} of {len(base)}.")


if __name__ == "__main__":
    main(sys.argv[1:])
