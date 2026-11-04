"""The two figures of the thesis results, from the final runs.

    python scripts/thesis_figures.py runs/babyai/final out_dir

  progress_by_step.png  mean progress after each step on the 112 tasks (temperature 0),
                        baseline (dashed) and harness (solid), one panel per main model;
  models_gain.png       paired difference in progress (harness - baseline) on the 28-task
                        subset, mean over seeds 1-3 with its 95% bootstrap interval, one
                        row per model, ordered by baseline progress.
Everything is read from the run directories; nothing is typed in by hand.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report as rp  # noqa: E402
from final_report import NAMES, model_rows  # noqa: E402

MAIN = ["qwen2.5_7b", "llama3.1_8b", "phi4-mini", "mistral_7b-instruct-v0.2-q4_K_M"]


def plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as p
    p.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    return p


def mean_curve(run):
    curves = [rp.progress_curve(run["logs"][i], run["examples"][i]["success"])
              for i in run["summary"]["ids"]]
    return [100 * rp.mean(c[t] for c in curves) for t in range(rp.MAX_STEPS)]


def progress_by_step(root, out):
    p = plt()
    fig, axes = p.subplots(1, 4, figsize=(12, 3.2), sharey=True)
    steps = range(1, rp.MAX_STEPS + 1)
    for ax, m in zip(axes, MAIN):
        b = rp.load(root / "all112" / m / "baseline_t0")
        f = rp.load(root / "all112" / m / "full_t0")
        ax.plot(steps, mean_curve(b), "--", color="0.4", label="baseline")
        ax.plot(steps, mean_curve(f), "-", color="C0", label="harness")
        ax.set_title(NAMES[m])
        ax.set_xlabel("step")
        ax.set_ylim(0, 100)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("mean progress rate (%)")
    axes[0].legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out / "progress_by_step.png", dpi=150)
    p.close(fig)


def models_gain(root, out):
    rows = [r for r in (model_rows(d) for d in sorted((root / "dev28").iterdir()) if d.is_dir())
            if "diff" in r]
    base = {r["model"]: float(r["seeds"][0].split()[0]) for r in rows}
    rows.sort(key=lambda r: base[r["model"]])
    p = plt()
    fig, ax = p.subplots(figsize=(6.2, 3.6))
    for y, r in enumerate(rows):
        m, lo, hi = (100 * x for x in r["diff"])
        held = r["model"] != "qwen2.5_7b"
        ax.plot([lo, hi], [y, y], "-", color="C0" if held else "C1", lw=2)
        ax.plot(m, y, "o", color="C0" if held else "C1")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{NAMES[r['model']]} ({base[r['model']]:.0f}%)" for r in rows])
    ax.axvline(0, color="0.5", lw=0.8)
    ax.set_xlabel("progress, harness minus baseline (percentage points)")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "models_gain.png", dpi=150)
    p.close(fig)


if __name__ == "__main__":
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    progress_by_step(root, out)
    models_gain(root, out)
