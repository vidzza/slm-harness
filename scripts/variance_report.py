"""Summarize repeated sampled runs: mean ± sd over seeds, and paired differences.

    python scripts/variance_report.py runs/babyai/qwen2.5_7b/var baseline v2 v3 [v4]

Expects <dir>/<name>_s<seed>/ run directories. For each configuration it
reports progress and success as mean ± sample standard deviation over seeds.
For each pair it reports the per-task progress difference averaged over seeds,
with a bootstrap 95% interval over tasks (tasks resampled, seeds averaged), so
two configurations are only called different if the interval excludes zero.
"""
import json
import random
import statistics as st
import sys
from pathlib import Path


def load(d, name):
    runs = sorted(Path(d).glob(f"{name}_s*"))
    out = []
    for r in runs:
        if not (r / "summary.json").exists():
            continue
        ex = {e["id"]: e for e in map(json.loads, (r / "examples.jsonl").read_text().splitlines())}
        out.append((r.name, json.loads((r / "summary.json").read_text()), ex))
    return out


def fmt(xs, pct=True):
    k = 100 if pct else 1
    if len(xs) < 2:
        return f"{k * xs[0]:.1f}" if xs else "—"
    return f"{k * st.mean(xs):.1f} ± {k * st.stdev(xs):.1f}"


def per_task_mean(runs, key):
    ids = runs[0][1]["ids"]
    return {i: st.mean(float(ex[i][key]) for _, _, ex in runs) for i in ids}


def bootstrap_diff(a, b, n=5000, seed=0):
    ids = list(a)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n):
        sample = [rng.choice(ids) for _ in ids]
        diffs.append(st.mean(b[i] - a[i] for i in sample))
    diffs.sort()
    return st.mean(b[i] - a[i] for i in ids), diffs[int(0.025 * n)], diffs[int(0.975 * n)]


def main(d, names):
    data = {n: load(d, n) for n in names}
    data = {n: r for n, r in data.items() if r}
    first = next(iter(data.values()))
    print(f"{len(first[0][1]['ids'])} tasks, temperature "
          f"{first[0][1]['settings']['llm']['temperature']}, seeds per configuration: "
          + ", ".join(f"{n}={len(r)}" for n, r in data.items()) + "\n")
    print("| Configuration | Progress (%) | Success (%) | Grounding (%) |")
    print("|---|---|---|---|")
    for n, runs in data.items():
        print(f"| {n} | {fmt([s['progress_rate'] for _, s, _ in runs])} | "
              f"{fmt([s['success_rate'] for _, s, _ in runs])} | "
              f"{fmt([s['grounding_acc'] for _, s, _ in runs])} |")
    print("\nPaired difference in progress (percentage points), tasks bootstrapped:\n")
    print("| Comparison | Mean difference | 95% interval | Different? |")
    print("|---|---|---|---|")
    names = list(data)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            pa, pb = per_task_mean(data[a], "progress"), per_task_mean(data[b], "progress")
            m, lo, hi = bootstrap_diff(pa, pb)
            print(f"| {b} − {a} | {100 * m:+.1f} | [{100 * lo:+.1f}, {100 * hi:+.1f}] | "
                  f"{'yes' if lo > 0 or hi < 0 else 'no'} |")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
