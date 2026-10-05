"""Local results dashboard: every run, every comparison, figures saved for the thesis.

    python scripts/dashboard.py                    # scans runs/, writes dashboard/
    python scripts/dashboard.py --root runs --out dashboard
    open dashboard/index.html

AgentBoard's own panel is a Weights & Biases web report; it is disabled here
(slm_harness/agentboard.py) so that no run data leaves the machine. This script
is the local replacement. It reads only the run directories (summary.json,
examples.jsonl, logs/<env>.jsonl) and writes:

    dashboard/index.html       run registry, baseline coverage, comparison tables
    dashboard/figures/*.png    150 dpi figures, ready for \\includegraphics

Runs are grouped by (model, task ids, temperature): only runs in the same group
are compared. Repeated sampled runs named <arm>_s<seed> are pooled per arm
(mean over seeds). Smoke runs (4 tasks) are listed but not plotted.
"""
import argparse
import collections
import html
import json
import re
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report as rp   # noqa: E402  (loading, behavior, progress_curve)

ROOT = Path(__file__).resolve().parents[1]
MIN_TASKS = 10


# ---------------------------------------------------------------- discovery
def discover(root):
    runs = []
    for s in sorted(Path(root).rglob("summary.json")):
        d = s.parent
        if not (d / "examples.jsonl").exists():
            continue
        summ = json.loads(s.read_text())
        name = str(d.relative_to(root))
        m = re.match(r"(.+)_s(\d+)$", d.name)
        arm = m.group(1) if m else d.name
        temp = summ.get("settings", {}).get("llm", {}).get("temperature", 0.0)
        runs.append({"dir": d, "name": name, "arm": arm, "seed": int(m.group(2)) if m else None,
                     "summary": summ, "temperature": temp,
                     "group": (summ["model"], tuple(summ["ids"]), temp)})
    return runs


def group_label(key):
    model, ids, temp = key
    return f"{model} · {len(ids)} tasks · T={temp}"


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def pooled_arms(runs):
    """{arm: [loaded run, ...]} for one group; baseline first."""
    arms = collections.defaultdict(list)
    for r in runs:
        arms[r["arm"]].append(rp.load(r["dir"]))
    order = sorted(arms, key=lambda a: (not a.endswith("baseline") and a != "baseline", a))
    return {a: arms[a] for a in order}


def is_baseline(arm_runs):
    return arm_runs[0]["summary"]["config"] == "baseline"


def task_progress(arm_runs):
    """Per-task progress averaged over seeds."""
    ids = arm_runs[0]["summary"]["ids"]
    return {i: st.mean(r["examples"][i]["progress"] for r in arm_runs) for i in ids}


def bootstrap(diffs, n=4000, seed=0):
    import random
    rng = random.Random(seed)
    xs = list(diffs)
    means = sorted(st.mean(rng.choice(xs) for _ in xs) for _ in range(n))
    return means[int(0.025 * n)], means[int(0.975 * n)]


# ---------------------------------------------------------------- figures
def plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as p
    p.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    return p


def fig_curves(arms, path, title):
    p = plt()
    fig, axes = p.subplots(1, 3, figsize=(12, 3.6), sharey=True)
    for ax, diff in zip(axes, (None, "easy", "hard")):
        n = 0
        for arm, rs in arms.items():
            curves = []
            for r in rs:
                ids = [i for i in r["summary"]["ids"]
                       if diff is None or r["examples"][i]["difficulty"] == diff]
                n = len(ids)
                curves += [rp.progress_curve(r["logs"][i], r["examples"][i]["success"]) for i in ids]
            m = [rp.mean(c[t] for c in curves) for t in range(rp.MAX_STEPS)]
            ax.plot(range(1, rp.MAX_STEPS + 1), m, "--" if is_baseline(rs) else "-",
                    color="0.35" if is_baseline(rs) else None, label=f"{arm} (n={len(rs)})"
                    if len(rs) > 1 else arm)
        ax.set_title({None: "all tasks", "easy": "easy", "hard": "hard"}[diff] + f" ({n})")
        ax.set_xlabel("step")
        ax.set_ylim(0, 1)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("mean progress rate")
    axes[0].legend(fontsize=7)
    fig.suptitle(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    p.close(fig)


def fig_arms(arms, path, title):
    """Progress per arm: one dot per run (seed), bar at the mean."""
    p = plt()
    fig, ax = p.subplots(figsize=(max(4, 0.9 * len(arms) + 1.5), 3.4))
    for x, (arm, rs) in enumerate(arms.items()):
        ys = [100 * r["summary"]["progress_rate"] for r in rs]
        ax.bar(x, st.mean(ys), color="0.75" if is_baseline(rs) else "#4C72B0", alpha=0.6, width=0.6)
        ax.scatter([x] * len(ys), ys, color="black", s=12, zorder=3)
        ax.text(x, st.mean(ys) + 2, f"{st.mean(ys):.1f}", ha="center", fontsize=8)
    ax.set_xticks(range(len(arms)), list(arms), rotation=30, ha="right")
    ax.set_ylabel("progress rate (%)")
    ax.set_ylim(0, 100)
    ax.set_title(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    p.close(fig)


def level_table(base_rs, arm_rs):
    bp, ap = task_progress(base_rs), task_progress(arm_rs)
    rows = collections.defaultdict(lambda: [[], []])
    for i in bp:
        name = base_rs[0]["logs"][i]["task_name"].replace("BabyAI-", "").replace("-v0", "")
        rows[name][0].append(bp[i])
        rows[name][1].append(ap[i])
    return sorted(((n, rp.mean(a), rp.mean(b)) for n, (a, b) in rows.items()),
                  key=lambda r: r[2] - r[1])


def fig_levels(base_rs, arm, arm_rs, path, title):
    p = plt()
    rows = level_table(base_rs, arm_rs)
    fig, ax = p.subplots(figsize=(6, 0.22 * len(rows) + 1.2))
    d = [100 * (b - a) for _, a, b in rows]
    ax.barh(range(len(rows)), d, color=["#C44E52" if x < 0 else "#4C72B0" for x in d])
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=7)
    ax.axvline(0, color="black", lw=0.6)
    ax.set_xlabel(f"progress change, {arm} − baseline (points)")
    ax.set_title(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    p.close(fig)


OUTCOMES = (("not_recognized", "not recognized", "#C44E52"), ("env_refused", "refused", "#DD8452"),
            ("bumped_wall", "into wall", "#CCB974"), ("revisited_view", "revisited view", "#8172B3"))


def failure_shares(arm_rs):
    tot = collections.Counter()
    for r in arm_rs:
        for i in r["summary"]["ids"]:
            tot += rp.behavior(r["logs"][i])
    return {k: tot[k] / max(tot["steps"], 1) for k, _, _ in OUTCOMES}, tot["steps"] / len(arm_rs)


def fig_failures(arms, path, title):
    p = plt()
    fig, ax = p.subplots(figsize=(max(4, 0.9 * len(arms) + 2.5), 3.4))
    for x, (arm, rs) in enumerate(arms.items()):
        shares, _ = failure_shares(rs)
        bottom = 0
        for k, label, color in OUTCOMES:
            ax.bar(x, 100 * shares[k], bottom=bottom, color=color, width=0.6,
                   label=label if x == 0 else None)
            bottom += 100 * shares[k]
    ax.set_xticks(range(len(arms)), list(arms), rotation=30, ha="right")
    ax.set_ylabel("% of steps")
    ax.set_title(title, fontsize=9)
    ax.legend(fontsize=7, bbox_to_anchor=(1.01, 1), loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    p.close(fig)


# ---------------------------------------------------------------- html
def table(header, rows):
    h = "".join(f"<th>{html.escape(str(c))}</th>" for c in header)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table>"


def pct(x):
    return f"{100 * x:.1f}"


def fmt_arm(rs, key):
    xs = [r["summary"].get(key) for r in rs if r["summary"].get(key) is not None]
    if not xs:
        return "—"
    if len(xs) == 1:
        return pct(xs[0])
    return f"{pct(st.mean(xs))} ± {100 * st.stdev(xs):.1f}"


CSS = """
:root{--bg:#fff;--fg:#1d1d1f;--mut:#6b6b70;--line:#e3e3e8;--acc:#2f5fa7;--warn:#a5481b}
@media (prefers-color-scheme:dark){:root{--bg:#141416;--fg:#ececf0;--mut:#9a9aa2;--line:#2c2c31;--acc:#7da7e8;--warn:#e89a6d}
img{background:#fff;border-radius:4px}}
body{background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,system-ui,sans-serif;margin:0 auto;max-width:1150px;padding:24px 16px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:36px 0 8px;border-bottom:1px solid var(--line);padding-bottom:4px}
h3{font-size:14px;margin:20px 0 6px}.mut{color:var(--mut)}.warn{color:var(--warn)}
table{border-collapse:collapse;font-size:12.5px;margin:6px 0 12px;display:block;overflow-x:auto}
th,td{border-bottom:1px solid var(--line);padding:4px 10px;text-align:left;white-space:nowrap}
th{font-weight:600;color:var(--mut)}img{max-width:100%;margin:6px 0}code{font-size:12px}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT / "runs"))
    ap.add_argument("--out", default=str(ROOT / "dashboard"))
    a = ap.parse_args()
    root, out = Path(a.root), Path(a.out)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    runs = discover(root)
    parts = [f"<h1>slm-harness — results</h1><p class='mut'>{len(runs)} runs under "
             f"<code>{html.escape(str(root))}</code>. Generated by <code>scripts/dashboard.py</code>; "
             "figures in <code>figures/</code>.</p>"]

    # coverage: which (model, task set, temperature) has a baseline
    groups = collections.defaultdict(list)
    for r in runs:
        groups[r["group"]].append(r)
    cov = []
    for key, rs in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[0][1]), kv[0][2])):
        base = [r for r in rs if r["summary"]["config"] == "baseline"]
        other = sorted({r["arm"] for r in rs if r["summary"]["config"] != "baseline"})
        cov.append([html.escape(key[0]), len(key[1]), key[2],
                    f"{len(base)} run(s)" if base else "<b class='warn'>none</b>",
                    html.escape(", ".join(other)) or "—"])
    parts.append("<h2>Baseline coverage</h2><p class='mut'>A harness run can only be compared "
                 "with a baseline on the same model, tasks and temperature.</p>")
    parts.append(table(["model", "tasks", "temperature", "baseline", "harness arms"], cov))

    # comparisons
    parts.append("<h2>Comparisons</h2>")
    figs = []
    for key, rs in sorted(groups.items(), key=lambda kv: (kv[0][0], -len(kv[0][1]), kv[0][2])):
        if len(key[1]) < MIN_TASKS or len({r["arm"] for r in rs}) < 2:
            continue
        arms = pooled_arms(rs)
        label, s = group_label(key), slug(group_label(key))
        parts.append(f"<h3>{html.escape(label)}</h3>")
        rows = []
        base_arm = next((a for a, x in arms.items() if is_baseline(x)), None)
        for arm, x in arms.items():
            _, steps = failure_shares(x)
            ci = "—"
            if base_arm and arm != base_arm:
                bp, xp = task_progress(arms[base_arm]), task_progress(x)
                d = [xp[i] - bp[i] for i in bp]
                lo, hi = bootstrap(d)
                ci = f"{100 * st.mean(d):+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"
            commits = sorted({r["summary"].get("provenance", {}).get("harness_commit") or "?"
                              for r in x})
            rows.append([html.escape(arm), len(x), fmt_arm(x, "progress_rate"),
                         fmt_arm(x, "success_rate"), fmt_arm(x, "grounding_acc"),
                         f"{steps:.0f}", ci, ", ".join(commits)])
        parts.append(table(["arm", "runs", "progress %", "success %", "grounding %",
                            "steps/run", "Δ progress vs baseline [95% CI]", "commit"], rows))
        f1 = f"curves_{s}.png"
        fig_curves(arms, out / "figures" / f1, label)
        f2 = f"arms_{s}.png"
        fig_arms(arms, out / "figures" / f2, label)
        f3 = f"failures_{s}.png"
        fig_failures(arms, out / "figures" / f3, label)
        parts += [f"<img src='figures/{f}' alt='{f}'>" for f in (f1, f2, f3)]
        figs += [f1, f2, f3]
        if base_arm:
            for arm, x in arms.items():
                if arm == base_arm:
                    continue
                f4 = f"levels_{s}_{slug(arm)}.png"
                fig_levels(arms[base_arm], arm, x, out / "figures" / f4, f"{label}: {arm}")
                figs.append(f4)
            parts.append("<p class='mut'>Per-level figures: " + ", ".join(
                f"<a href='figures/{f}'>{f}</a>" for f in figs if f.startswith(f"levels_{s}")) + "</p>")

    # registry
    reg = []
    for r in runs:
        su, pv = r["summary"], r["summary"].get("provenance", {})
        reg.append([html.escape(r["name"]), html.escape(su["model"]), su["config"], su["n"],
                    r["temperature"], su.get("settings", {}).get("seed", "—"),
                    pct(su["progress_rate"]), pct(su["success_rate"]), pct(su["grounding_acc"]),
                    f"{su['mean_steps']:.1f}", f"{su.get('seconds', 0) / 60:.0f}",
                    pv.get("harness_commit", "<span class='mut'>not recorded</span>"),
                    pv.get("started", "")])
    parts.append("<h2>All runs</h2>")
    parts.append(table(["run", "model", "config", "tasks", "T", "seed", "progress %", "success %",
                        "grounding %", "steps", "min", "commit", "started"], reg))

    (out / "index.html").write_text(
        f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
        f"content='width=device-width,initial-scale=1'><title>slm-harness results</title>"
        f"<style>{CSS}</style></head><body>{''.join(parts)}</body></html>")
    print(f"{len(runs)} runs, {len(figs)} figures -> {out / 'index.html'}")


if __name__ == "__main__":
    main()
