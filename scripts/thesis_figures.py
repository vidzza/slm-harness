"""The two figures of the thesis results, from the final runs.

    python scripts/thesis_figures.py runs/babyai/final out_dir

  progress_by_step.png  mean progress after each step on the 112 tasks (temperature 0),
                        baseline (dashed) and harness (solid), one panel per main model;
  models_gain.png       paired difference in progress (harness - baseline) on the 28-task
                        subset, mean over seeds 1-3 with its 95% bootstrap interval, one
                        row per model, ordered by baseline progress;
  gain_vs_baseline.png  gain in progress against progress without the harness on the 112
                        tasks (temperature 0), one point per model, with the Pearson r;
  ablation_progress.png mean progress (+/- sd over seeds 1-3) of every leave-one-out
                        configuration on the 28-task subset, one panel per ablated model;
  progress_by_step_all.png  as progress_by_step.png, for all ten models.
Everything is read from the run directories; nothing is typed in by hand.

    python scripts/thesis_figures.py runs/babyai/final out_dir [figure ...]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report as rp  # noqa: E402
from final_report import NAMES, model_rows  # noqa: E402

MAIN = ["qwen2.5_7b", "llama3.1_8b", "phi4-mini", "mistral_7b-instruct-v0.2-q4_K_M"]
NEWER = ["qwen3_8b", "qwen3.5_9b", "gemma3_4b", "gemma4_e4b", "granite3.3_8b", "olmo2_7b"]
ABLATION_ORDER = [("full", "harness"), ("minus_T", "without T"), ("minus_S", "without S"),
                  ("minus_E", "without E"), ("minus_L", "without L"), ("minus_C", "without C"),
                  ("baseline", "baseline")]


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


def summary_progress(d):
    return 100 * json.loads((d / "summary.json").read_text())["progress_rate"]


def gain_vs_baseline(root, out):
    pts = []
    for m in MAIN + NEWER:
        b = summary_progress(root / "all112" / m / "baseline_t0")
        f = summary_progress(root / "all112" / m / "full_t0")
        pts.append((m, b, f - b))
    n = len(pts)
    mx = sum(b for _, b, _ in pts) / n
    my = sum(g for _, _, g in pts) / n
    sxy = sum((b - mx) * (g - my) for _, b, g in pts)
    sxx = sum((b - mx) ** 2 for _, b, _ in pts)
    syy = sum((g - my) ** 2 for _, _, g in pts)
    r = sxy / (sxx * syy) ** 0.5
    slope = sxy / sxx
    p = plt()
    fig, ax = p.subplots(figsize=(6.2, 3.8))
    xs = [0, 60]
    ax.plot(xs, [my + slope * (x - mx) for x in xs], ":", color="0.5", lw=1)
    offsets = {"qwen3_8b": (-4, 6), "gemma4_e4b": (-10, -12), "qwen3.5_9b": (4, 4),
               "qwen2.5_7b": (4, 4), "gemma3_4b": (-30, -12), "phi4-mini": (4, -10),
               "granite3.3_8b": (4, -10), "llama3.1_8b": (4, 4), "olmo2_7b": (4, -4),
               "mistral_7b-instruct-v0.2-q4_K_M": (4, -4)}
    for m, b, g in pts:
        color = "C1" if m == "qwen2.5_7b" else "C0"
        ax.plot(b, g, "o", color=color)
        ax.annotate(NAMES[m], (b, g), textcoords="offset points", xytext=offsets.get(m, (4, 4)),
                    fontsize=8)
    ax.text(0.97, 0.95, f"r = {r:.2f}", transform=ax.transAxes, ha="right", va="top")
    ax.set_xlim(0, 60)
    ax.set_ylim(0, 60)
    ax.set_xlabel("progress without the harness (%)")
    ax.set_ylabel("gain in progress (points)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "gain_vs_baseline.png", dpi=150)
    p.close(fig)
    return r


def ablation_progress(root, out):
    models = ["qwen2.5_7b", "llama3.1_8b"]
    p = plt()
    fig, axes = p.subplots(1, 2, figsize=(9, 3.2), sharey=True)
    for ax, m in zip(axes, models):
        means, sds = [], []
        for cfg, _ in ABLATION_ORDER:
            v = [summary_progress(d) for d in sorted((root / "ablation" / m).glob(cfg + "_s*"))]
            mu = sum(v) / len(v)
            means.append(mu)
            sds.append((sum((x - mu) ** 2 for x in v) / (len(v) - 1)) ** 0.5)
        ys = range(len(ABLATION_ORDER))
        colors = ["C0"] + ["#9ecae1"] * (len(ABLATION_ORDER) - 2) + ["0.6"]
        ax.barh(list(ys), means, xerr=sds, color=colors, capsize=3, height=0.65)
        ax.axvline(means[0], color="C0", lw=0.8, ls="--")
        ax.axvline(means[-1], color="0.4", lw=0.8, ls="--")
        ax.set_yticks(list(ys))
        ax.set_yticklabels([lab for _, lab in ABLATION_ORDER])
        ax.set_xlim(0, 100)
        ax.set_title(NAMES[m] + (" (development)" if m == "qwen2.5_7b" else ""))
        ax.set_xlabel("mean progress rate (%)")
        ax.grid(axis="x", alpha=0.3)
    axes[0].invert_yaxis()      # shared y axis: invert once, harness on top
    fig.tight_layout()
    fig.savefig(out / "ablation_progress.png", dpi=150)
    p.close(fig)


def progress_by_step_all(root, out):
    p = plt()
    fig, axes = p.subplots(2, 5, figsize=(12, 5.6), sharey=True, sharex=True)
    steps = range(1, rp.MAX_STEPS + 1)
    for ax, m in zip(axes.flat, MAIN + NEWER):
        b = rp.load(root / "all112" / m / "baseline_t0")
        f = rp.load(root / "all112" / m / "full_t0")
        ax.plot(steps, mean_curve(b), "--", color="0.4", label="baseline")
        ax.plot(steps, mean_curve(f), "-", color="C0", label="harness")
        ax.set_title(NAMES[m])
        ax.set_ylim(0, 100)
        ax.grid(alpha=0.3)
    for ax in axes[1]:
        ax.set_xlabel("step")
    for ax in axes[:, 0]:
        ax.set_ylabel("mean progress (%)")
    axes[0, 0].legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out / "progress_by_step_all.png", dpi=150)
    p.close(fig)


FIGURES = {"progress_by_step": progress_by_step, "models_gain": models_gain,
           "gain_vs_baseline": gain_vs_baseline, "ablation_progress": ablation_progress,
           "progress_by_step_all": progress_by_step_all}


if __name__ == "__main__":
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[3:] or FIGURES:
        result = FIGURES[name](root, out)
        print(name, "" if result is None else f"(r = {result:.3f})")
