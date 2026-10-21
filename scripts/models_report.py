"""Baseline vs harness for several small models: each model is compared only
with itself, on the same tasks without and with the harness.

    python scripts/models_report.py --out results/2026-10-07_models \
        qwen2.5:7b=runs/babyai/qwen2.5_7b/dev28_baseline,runs/babyai/qwen2.5_7b/dev28_full_v3 \
        llama3.1:8b=runs/babyai/llama3.1_8b/dev28_baseline,runs/babyai/llama3.1_8b/dev28_full ...

Writes MODELS.md (table) and models.png (figure).
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report as rp                          # noqa: E402


def not_recognized(run):
    steps = bad = 0
    for i in run["summary"]["ids"]:
        b = rp.behavior(run["logs"][i])
        steps += b["steps"]
        bad += b["not_recognized"]
    return bad / max(steps, 1)


def sign(base, full):
    ids = base["summary"]["ids"]
    up = sum(full["examples"][i]["progress"] > base["examples"][i]["progress"] + 1e-9 for i in ids)
    down = sum(full["examples"][i]["progress"] < base["examples"][i]["progress"] - 1e-9 for i in ids)
    return up, down, rp.sign_test_p(up, down)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("pairs", nargs="+", help="label=baseline_dir,harness_dir")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    rows, ids = [], None
    for pair in a.pairs:
        label, dirs = pair.split("=", 1)
        b, f = (rp.load(d) for d in dirs.split(","))
        if b["summary"]["ids"] != f["summary"]["ids"]:
            raise SystemExit(f"{label}: baseline and harness ran different tasks")
        ids = ids or b["summary"]["ids"]
        if b["summary"]["ids"] != ids:
            raise SystemExit(f"{label}: different tasks from the other models")
        rows.append((label, b, f))

    md = [f"# Small models, baseline vs harness — BabyAI, {len(ids)} tasks", "",
          "| Model | Progress base → harness (%) | Success base → harness (%) | "
          "Not recognized, base → harness (% steps) | Tasks up / down | Sign test p |",
          "|---|---|---|---|---|---|"]
    for label, b, f in rows:
        sb, sf = b["summary"], f["summary"]
        up, down, p = sign(b, f)
        md.append(f"| {label} | {rp.pct(sb['progress_rate'])} → {rp.pct(sf['progress_rate'])} | "
                  f"{rp.pct(sb['success_rate'])} → {rp.pct(sf['success_rate'])} | "
                  f"{100 * not_recognized(b):.1f} → {100 * not_recognized(f):.1f} | "
                  f"{up} / {down} | {p:.1g} |")
    (out / "MODELS.md").write_text("\n".join(md) + "\n")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 3.4))
    x = range(len(rows))
    ax.bar([i - 0.18 for i in x], [100 * b["summary"]["progress_rate"] for _, b, _ in rows],
           0.36, color="0.7", label="without harness")
    ax.bar([i + 0.18 for i in x], [100 * f["summary"]["progress_rate"] for _, _, f in rows],
           0.36, color="#4C72B0", label="with harness")
    ax.set_xticks(list(x), [r[0] for r in rows])
    ax.set_ylabel("progress rate (%)")
    ax.set_ylim(0, 100)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out / "models.png", dpi=150)
    print("\n".join(md))


if __name__ == "__main__":
    main()
