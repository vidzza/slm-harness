"""Compare a baseline run against AgentBoard's published per-task results.

    python scripts/check_reproduction.py runs/babyai/mistral7b/dev28_baseline mistral-7b

The published results in data/baseline_results/<model>/<env>.txt list success,
progress and grounding for every task. This script matches them to our run on
the same task ids. If our baseline is far from the published one, differences
between baseline and harness cannot be trusted either.
"""
import json
import re
import sys
from pathlib import Path

from slm_harness.agentboard import AGENTBOARD

LINE = re.compile(r"\[EXP\] (\d+): \[success_rate\]: (\S+), \[progress_rate\]: (\S+), "
                  r"\[grounding_acc\]: (\S+),")


def published(model_dir, env):
    out = {}
    for line in open(AGENTBOARD / "data" / "baseline_results" / model_dir / f"{env}.txt"):
        m = LINE.match(line)
        if m:
            i, sr, pr, gr = m.groups()
            out[int(i)] = {"success": sr in ("1", "True"), "progress": float(pr),
                           "grounding_acc": float(gr)}
    return out


def main(run_dir, model_dir):
    run = Path(run_dir)
    env = json.loads((run / "summary.json").read_text())["env"]
    ours = {r["id"]: r for r in map(json.loads, (run / "examples.jsonl").read_text().splitlines())}
    pub = published(model_dir, env)
    ids = sorted(ours)

    def mean(xs):
        return sum(xs) / len(xs)
    print(f"{env}, {len(ids)} tasks, ours ({run}) vs published ({model_dir})\n")
    print("| | published | ours |")
    print("|---|---|---|")
    for key, label in (("success", "success rate (%)"), ("progress", "progress rate (%)"),
                       ("grounding_acc", "grounding accuracy (%)")):
        print(f"| {label} | {100 * mean([float(pub[i][key]) for i in ids]):.1f} | "
              f"{100 * mean([float(ours[i][key]) for i in ids]):.1f} |")
    same_success = sum(pub[i]["success"] == ours[i]["success"] for i in ids)
    same_progress = sum(abs(pub[i]["progress"] - ours[i]["progress"]) < 1e-9 for i in ids)
    print(f"\nSame success outcome on {same_success}/{len(ids)} tasks; "
          f"identical progress on {same_progress}/{len(ids)}.")
    print("\nPer task (id: published progress -> ours):")
    print("  " + "  ".join(f"{i}:{pub[i]['progress']:.2f}->{ours[i]['progress']:.2f}" for i in ids))


if __name__ == "__main__":
    main(*sys.argv[1:3])
