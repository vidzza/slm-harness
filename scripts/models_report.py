"""Baseline vs harness for several small models, with AgentBoard's published
results for larger models on the same tasks as reference.

    python scripts/models_report.py --out results/2026-10-07_models \
        qwen2.5:7b=runs/babyai/qwen2.5_7b/dev28_baseline,runs/babyai/qwen2.5_7b/dev28_full_v3 \
        llama3.1:8b=runs/babyai/llama3.1_8b/dev28_baseline,runs/babyai/llama3.1_8b/dev28_full ...

Writes MODELS.md (tables) and models.png (figure). Published results are read
from AgentBoard's data/baseline_results/<model>/babyai.txt and restricted to the
task ids of our runs.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report as rp                          # noqa: E402
from check_reproduction import published     # noqa: E402

REFERENCE = [("gpt-4", "GPT-4"), ("gpt-35-turbo", "GPT-3.5-Turbo"), ("claude2", "Claude 2"),
             ("deepseek-67b", "DeepSeek-67B"), ("llama2-70b", "Llama-2-70B")]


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
    md += ["", "Reference: AgentBoard's published results on the same task ids "
           "(2023, no harness, served differently):", "",
           "| Model | Progress (%) | Success (%) |", "|---|---|---|"]
    refs = []
    for key, name in REFERENCE:
        pub = published(key, "babyai")
        pr = rp.mean(pub[i]["progress"] for i in ids)
        sr = rp.mean(float(pub[i]["success"]) for i in ids)
        refs.append((name, pr))
        md.append(f"| {name} | {rp.pct(pr)} | {rp.pct(sr)} |")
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
    for name, pr in refs[:2] + refs[-1:]:
        ax.axhline(100 * pr, ls=":", color="0.3", lw=0.8)
        ax.text(len(rows) - 0.45, 100 * pr + 1, f"{name} (published)", fontsize=7, ha="right")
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
