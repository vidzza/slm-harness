"""Results by task complexity, and the trade-offs of the harness in time and context.

    python scripts/complexity_tradeoffs.py <runs>/final/all112 <AgentBoard>/data/babyai/test.jsonl [--latex]

<runs>/final/all112/<model>/{baseline_t0,full_t0} are the runs on all 112 BabyAI tasks at
temperature 0 (results/2026-11-04_grogu/runs_final.tar.gz). test.jsonl is AgentBoard's
task file, which lists the subgoals of every task; the progress of a task is the share of
those subgoals reached.

Complexity is the number of subgoals of a task. AgentBoard labels a task "hard" when it
has four to six subgoals and "easy" when it has one to three. The easy tasks are split once
more, at the point where a task needs more than finding and reaching one object:
  low     1-2 subgoals  (69 tasks)
  medium  3 subgoals    (17 tasks)
  high    4-6 subgoals  (26 tasks, AgentBoard's "hard")
For each model and level it reports progress and success without and with the harness,
the tasks whose progress went up / down, and a two-sided sign test on those tasks.

Trade-offs, from the summary every run writes:
  time per task and per solved task (wall clock; several runs shared the two GPUs, so
  time compares the arms only roughly), model calls per step (retries), prompt tokens per
  call (the context the model reads at each call) and output tokens per call.
With --latex the rows are printed as LaTeX table rows (body only). With --figure and a
third argument, the figure complexity_progress.png is written to that folder:

    python scripts/complexity_tradeoffs.py <all112> <test.jsonl> <out_dir> --figure
"""
import json
import math
import sys
from collections import Counter
from pathlib import Path

MODELS = [  # folder, name in the thesis, in the order of the thesis tables
    ("qwen2.5_7b", "Qwen2.5-7B"), ("llama3.1_8b", "Llama-3.1-8B"),
    ("phi4-mini", "Phi-4-mini"), ("mistral_7b-instruct-v0.2-q4_K_M", "Mistral-7B"),
    ("qwen3_8b", "Qwen3-8B"), ("qwen3.5_9b", "Qwen3.5-9B"), ("gemma3_4b", "Gemma3-4B"),
    ("gemma4_e4b", "Gemma4-E4B"), ("granite3.3_8b", "Granite3.3-8B"), ("olmo2_7b", "OLMo2-7B"),
]
LEVELS = [("low", (1, 2)), ("medium", (3,)), ("high", (4, 5, 6))]


def sign_p(up, down):
    n, k = up + down, min(up, down)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def load(d):
    s = json.loads((d / "summary.json").read_text())
    ex = {e["id"]: e for e in map(json.loads, (d / "examples.jsonl").read_text().splitlines())}
    return s, ex


def level_of(n):
    return next(name for name, ns in LEVELS if n in ns)


def ptex(p):
    if p >= 0.001:
        return f"{p:.3f}"
    m, e = f"{p:.0e}".split("e")
    return f"${m}\\times 10^{{{int(e)}}}$"


def main(root, tasks, latex):
    rows = [json.loads(line) for line in Path(tasks).read_text().splitlines()]
    nsub = {r["id"]: len(r["subgoals"]) for r in rows}
    level = {i: level_of(n) for i, n in nsub.items()}
    # AgentBoard's own label must agree with the split: hard <=> four or more subgoals
    assert all((r["difficulty"] == "hard") == (nsub[r["id"]] >= 4) for r in rows)
    count = Counter(level.values())
    print("tasks per level:", dict(count), " subgoals:", dict(sorted(Counter(nsub.values()).items())))

    print("\n## Progress / success by complexity (baseline -> harness), all 112 tasks, T=0\n")
    means = {lv: [] for lv, _ in LEVELS}
    for folder, name in MODELS:
        (sb, b), (sf, f) = load(Path(root) / folder / "baseline_t0"), load(Path(root) / folder / "full_t0")
        assert set(b) == set(f) == set(level), name
        cells, tex = [], []
        for lv, _ in LEVELS:
            ids = [i for i in b if level[i] == lv]
            pb = 100 * sum(b[i]["progress"] for i in ids) / len(ids)
            pf = 100 * sum(f[i]["progress"] for i in ids) / len(ids)
            sb_ = 100 * sum(b[i]["success"] for i in ids) / len(ids)
            sf_ = 100 * sum(f[i]["success"] for i in ids) / len(ids)
            up = sum(f[i]["progress"] > b[i]["progress"] for i in ids)
            down = sum(f[i]["progress"] < b[i]["progress"] for i in ids)
            p = sign_p(up, down)
            means[lv].append((pb, pf, sb_, sf_))
            cells.append(f"{lv}: prog {pb:.1f}->{pf:.1f} ({pf - pb:+.1f}) succ {sb_:.1f}->{sf_:.1f} "
                         f"up/down {up}/{down} p={p:.2g}")
            tex.append(f"{pb:.1f} & {pf:.1f} & {up} / {down}")
        if latex:
            print(f"    {name:<14} & " + " & ".join(tex) + r" \\")
        else:
            print(f"{name:<14} " + " | ".join(cells))
    print()
    for lv, _ in LEVELS:
        m = means[lv]
        avg = [sum(x[k] for x in m) / len(m) for k in range(4)]
        gains = [x[1] - x[0] for x in m]
        print(f"mean over models, {lv}: progress {avg[0]:.1f}->{avg[1]:.1f} (+{avg[1] - avg[0]:.1f}, "
              f"range {min(gains):+.1f}..{max(gains):+.1f}); success {avg[2]:.1f}->{avg[3]:.1f} "
              f"(+{avg[3] - avg[2]:.1f})")

    print("\n## Trade-offs (baseline -> harness), all 112 tasks, T=0\n")
    for folder, name in MODELS:
        out, tex = [], []
        for arm in ("baseline_t0", "full_t0"):
            s, ex = load(Path(root) / folder / arm)
            steps = sum(e["steps"] for e in ex.values())
            solved = sum(e["success"] for e in ex.values())
            out.append(dict(t_task=s["seconds"] / s["n"], t_solved=s["seconds"] / solved / 60,
                            calls_step=s["llm_calls"] / steps,
                            ctx=s["prompt_tokens"] / s["llm_calls"],
                            gen=s["completion_tokens"] / s["llm_calls"]))
        b, f = out
        if latex:
            print(f"    {name:<14} & {b['t_task']:.0f} $\\to$ {f['t_task']:.0f} & "
                  f"{b['t_solved']:.1f} $\\to$ {f['t_solved']:.1f} & "
                  f"{b['calls_step']:.2f} $\\to$ {f['calls_step']:.2f} & "
                  f"{b['ctx']:,.0f} $\\to$ {f['ctx']:,.0f} & "
                  f"{b['gen']:.0f} $\\to$ {f['gen']:.0f} \\\\".replace(",", "{,}"))
        else:
            print(f"{name:<14} s/task {b['t_task']:.0f}->{f['t_task']:.0f}  "
                  f"min/solved {b['t_solved']:.1f}->{f['t_solved']:.1f}  "
                  f"calls/step {b['calls_step']:.2f}->{f['calls_step']:.2f}  "
                  f"prompt tok/call {b['ctx']:.0f}->{f['ctx']:.0f}  "
                  f"output tok/call {b['gen']:.1f}->{f['gen']:.1f}")


def figure(root, tasks, out):
    """complexity_progress.png: progress without and with the harness at each level of
    complexity, one line per model (the development model in orange), mean in bold."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as p
    p.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    rows = [json.loads(line) for line in Path(tasks).read_text().splitlines()]
    level = {r["id"]: level_of(len(r["subgoals"])) for r in rows}
    titles = {"low": "Low (1–2 subgoals, {} tasks)", "medium": "Medium (3 subgoals, {} tasks)",
              "high": "High (4–6 subgoals, {} tasks)"}
    fig, axes = p.subplots(1, 3, figsize=(9, 3.4), sharey=True)
    for ax, (lv, _) in zip(axes, LEVELS):
        ids = [i for i in level if level[i] == lv]
        pairs = []
        for folder, name in MODELS:
            b = load(Path(root) / folder / "baseline_t0")[1]
            f = load(Path(root) / folder / "full_t0")[1]
            pb = 100 * sum(b[i]["progress"] for i in ids) / len(ids)
            pf = 100 * sum(f[i]["progress"] for i in ids) / len(ids)
            pairs.append((pb, pf))
            dev = folder == "qwen2.5_7b"
            ax.plot([0, 1], [pb, pf], "o-", ms=3, lw=1.6 if dev else 0.9,
                    color="C1" if dev else "0.65", zorder=3 if dev else 2)
        mb = sum(x for x, _ in pairs) / len(pairs)
        mf = sum(y for _, y in pairs) / len(pairs)
        ax.plot([0, 1], [mb, mf], "o-", color="C0", lw=2.6, ms=6, zorder=4)
        ax.annotate(f"{mb:.1f}", (0, mb), xytext=(-8, 0), textcoords="offset points",
                    ha="right", va="center", color="C0", fontsize=8)
        ax.annotate(f"{mf:.1f}", (1, mf), xytext=(8, 0), textcoords="offset points",
                    ha="left", va="center", color="C0", fontsize=8)
        ax.set_title(titles[lv].format(len(ids)), fontsize=9)
        ax.set_xticks([0, 1], ["without\nharness", "with\nharness"])
        ax.set_xlim(-0.45, 1.45)
        ax.set_ylim(0, 100)
    axes[0].set_ylabel("progress (%)")
    axes[0].plot([], [], "o-", color="C0", lw=2.6, label="mean of ten models")
    axes[0].plot([], [], "o-", color="C1", lw=1.6, ms=3, label="Qwen2.5-7B (development)")
    axes[0].plot([], [], "o-", color="0.65", lw=0.9, ms=3, label="other models")
    axes[0].legend(fontsize=7, loc="upper left", frameon=False)
    fig.tight_layout()
    Path(out).mkdir(parents=True, exist_ok=True)
    fig.savefig(Path(out) / "complexity_progress.png", dpi=150)
    print("wrote", Path(out) / "complexity_progress.png")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--figure" in sys.argv and len(args) == 3:
        figure(*args)
    elif len(args) == 2:
        main(args[0], args[1], "--latex" in sys.argv)
    else:
        sys.exit(__doc__)
