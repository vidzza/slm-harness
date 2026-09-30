"""Build a markdown report (+ figure) comparing a baseline run with a harness run.

    python scripts/report.py --base runs/babyai/qwen2.5_7b/all112_baseline \
        --full runs/babyai/qwen2.5_7b/all112_full --out results/2026-09-30_qwen2.5_7b \
        [--loo-full runs/.../dev28_full_v2 --loo runs/.../dev28_minus_C ...] \
        [--noquirk runs/.../dev28_full_noquirk] [--repro DIR:published_model ...]

Everything in the report is computed from the run directories: summary.json,
examples.jsonl, trace.jsonl (harness, one record per agent step) and
logs/<env>.jsonl (AgentBoard, with the progress rate after every step).
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

MAX_STEPS = 30
CYCLE_WINDOW = 6


# ---------------------------------------------------------------- loading
def read_concat_json(path):
    s, dec, i, out = Path(path).read_text(), json.JSONDecoder(), 0, []
    while True:
        while i < len(s) and s[i].isspace():
            i += 1
        if i >= len(s):
            return out
        obj, i = dec.raw_decode(s, i)
        out.append(obj)


def load(run_dir):
    d = Path(run_dir)
    summary = json.loads((d / "summary.json").read_text())
    examples = {r["id"]: r for r in map(json.loads, (d / "examples.jsonl").read_text().splitlines())}
    trace = [json.loads(l) for l in (d / "trace.jsonl").read_text().splitlines()] \
        if (d / "trace.jsonl").exists() else []
    logs = {e["id"]: e for e in read_concat_json(d / "logs" / f"{summary['env']}.jsonl")}
    # trace episodes are numbered in run order; map them to task ids
    order = summary["ids"]
    by_task = collections.defaultdict(list)
    for t in trace:
        by_task[order[t["episode"]]].append(t)
    return {"dir": d, "summary": summary, "examples": examples, "trace": trace,
            "trace_by_task": by_task, "logs": logs}


# ---------------------------------------------------------------- per-task behavior
def turns(log):
    return list(log["trajectory"].values())


def behavior(log):
    """Failure-mode counts for one task, read from AgentBoard's trajectory."""
    ts = turns(log)
    acts = [t.get("Action", "") or "" for t in ts]
    obs = [t.get("Observation", "") or "" for t in ts]
    b = collections.Counter()
    b["steps"] = len(acts)
    for o in obs:
        if "The action is not recognized" in o:
            b["not_recognized"] += 1
        elif o.startswith("You cannot") or "You cannot" in o[:60]:
            b["env_refused"] += 1
        elif "There is a barrier" in o:
            b["bumped_wall"] += 1
    b["check_actions"] = sum("check" in a.lower() for a in acts)
    for i in range(1, len(obs)):
        window = obs[max(0, i - CYCLE_WINDOW):i - 1]
        if obs[i] in window and "not recognized" not in obs[i]:
            b["revisited_view"] += 1
    run = best = 1
    for a, c in zip(acts, acts[1:]):
        run = run + 1 if a == c else 1
        best = max(best, run)
    b["longest_same_action"] = best if acts else 0
    return b


def progress_curve(log, success):
    curve, r = [], 0.0
    changes = {int(s): float(v) for s, v in log.get("score_change_record", [])}
    for t in range(MAX_STEPS):
        r = max(r, changes.get(t, r))
        curve.append(r)
    if success:     # AgentBoard stops at completion; the agent stays at 1.0
        first = next((i for i, v in enumerate(curve) if v >= 1.0), None)
        if first is not None:
            curve[first:] = [1.0] * (MAX_STEPS - first)
    return curve


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def pct(x):
    return f"{100 * x:.1f}"


# ---------------------------------------------------------------- sections
def headline(base, full):
    sb, sf = base["summary"], full["summary"]
    rows = [("Success rate (%)", "success_rate", True), ("Progress rate (%)", "progress_rate", True),
            ("Progress, easy tasks (%)", "progress_rate_easy", True),
            ("Progress, hard tasks (%)", "progress_rate_hard", True),
            ("Success, easy tasks (%)", "success_rate_easy", True),
            ("Success, hard tasks (%)", "success_rate_hard", True),
            ("Grounding accuracy (%)", "grounding_acc", True),
            ("Mean steps per task", "mean_steps", False)]
    out = ["| Metric | Baseline | Full harness | Change |", "|---|---|---|---|"]
    for label, k, p in rows:
        a, b = sb.get(k), sf.get(k)
        if a is None or b is None:
            continue
        if p:
            out.append(f"| {label} | {pct(a)} | {pct(b)} | {100 * (b - a):+.1f} pts |")
        else:
            out.append(f"| {label} | {a:.1f} | {b:.1f} | {b - a:+.1f} |")
    out.append(f"| Model calls | {sb['llm_calls']} | {sf['llm_calls']} | {sf['llm_calls'] - sb['llm_calls']:+d} |")
    out.append(f"| Prompt tokens (M) | {sb['prompt_tokens'] / 1e6:.2f} | {sf['prompt_tokens'] / 1e6:.2f} | "
               f"{(sf['prompt_tokens'] - sb['prompt_tokens']) / 1e6:+.2f} |")
    out.append(f"| Wall-clock (min) | {sb['seconds'] / 60:.0f} | {sf['seconds'] / 60:.0f} | |")
    return "\n".join(out)


def per_task(base, full):
    ids = base["summary"]["ids"]
    better = [i for i in ids if full["examples"][i]["progress"] > base["examples"][i]["progress"] + 1e-9]
    worse = [i for i in ids if full["examples"][i]["progress"] < base["examples"][i]["progress"] - 1e-9]
    solved_gained = [i for i in ids if full["examples"][i]["success"] and not base["examples"][i]["success"]]
    solved_lost = [i for i in ids if base["examples"][i]["success"] and not full["examples"][i]["success"]]
    return better, worse, solved_gained, solved_lost


def sign_test_p(better, worse):
    """Two-sided exact sign test on tasks whose progress changed."""
    from math import comb
    n, k = better + worse, min(better, worse)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(0, k + 1)) / 2 ** n)


def by_level(base, full):
    rows = collections.defaultdict(lambda: [[], []])
    for i in base["summary"]["ids"]:
        name = base["logs"][i]["task_name"].replace("BabyAI-", "").replace("-v0", "")
        rows[name][0].append(base["examples"][i]["progress"])
        rows[name][1].append(full["examples"][i]["progress"])
    out = ["| BabyAI level | Tasks | Baseline progress | Full progress | Change |", "|---|---|---|---|---|"]
    for name, (a, b) in sorted(rows.items(), key=lambda kv: mean(kv[1][1]) - mean(kv[1][0]), reverse=True):
        out.append(f"| {name} | {len(a)} | {pct(mean(a))} | {pct(mean(b))} | {100 * (mean(b) - mean(a)):+.1f} |")
    return "\n".join(out)


def failure_modes(base, full):
    agg = []
    for arm in (base, full):
        c = collections.Counter()
        longest = []
        for i in arm["summary"]["ids"]:
            b = behavior(arm["logs"][i])
            longest.append(b.pop("longest_same_action"))
            c.update(b)
        agg.append((c, longest))
    (cb, lb), (cf, lf) = agg
    rows = [("Steps taken (total)", "steps"),
            ("Actions the environment did not recognize", "not_recognized"),
            ("Actions the environment refused (\"You cannot…\")", "env_refused"),
            ("Walked into a wall", "bumped_wall"),
            ("Asked for the valid-action list", "check_actions"),
            ("Returned to a view seen in the last 6 steps (cycling)", "revisited_view")]
    out = ["| What the agent's steps went to | Baseline | Full harness |", "|---|---|---|"]
    for label, k in rows:
        sb, sf = cb["steps"], cf["steps"]
        if k == "steps":
            out.append(f"| {label} | {sb} | {sf} |")
        else:
            out.append(f"| {label} | {cb[k]} ({pct(cb[k] / sb)}% of steps) | "
                       f"{cf[k]} ({pct(cf[k] / sf)}% of steps) |")
    out.append(f"| Longest run of the same action, mean over tasks | {mean(lb):.1f} | {mean(lf):.1f} |")
    return "\n".join(out)


def mechanisms(full):
    tr = full["trace"]
    gates = collections.Counter(g for t in tr for g in t["gates"])
    outcomes = collections.Counter(t["outcome"] for t in tr)
    notes = sum(bool(t.get("repeat_note")) for t in tr)
    fp = [r for t in tr for r in t.get("rejected_but_valid", [])]
    validated = any("rejected_but_valid" in t for t in tr)
    rewrites = sum(1 for t in tr if (t.get("action") or "").startswith("pickup ")
                   and "pick up" in (t.get("raw_output") or "").lower())
    labels = {"malformed_action": "T: action not in the grammar",
              "ungrounded_object": "T: object not in the latest observation",
              "precondition": "L: precondition the environment enforces"}
    out = ["| Mechanism | Count |", "|---|---|"]
    out.append(f"| Agent steps | {len(tr)} |")
    for g, n in gates.most_common():
        out.append(f"| Rejected before execution — {labels.get(g, g)} | {n} |")
    out.append(f"| … steps where the model then produced a valid action | {outcomes.get('recovered', 0)} |")
    out.append(f"| … steps where it was still invalid after 2 retries | {outcomes.get('unrecovered', 0)} |")
    out.append(f"| E: loop notes added to the prompt | {notes} |")
    out.append(f"| T: \"pick up\" rewritten to the environment's \"pickup\" | {rewrites} |")
    out.append("| Rejections that were actually valid actions (false positives) | "
               + (f"{len(fp)}" if validated else "not measured in this run") + " |")
    return "\n".join(out)


def task_stories(base, full, ids, limit=12):
    out = []
    for i in ids[:limit]:
        lb, lf = base["logs"][i], full["logs"][i]
        bb, bf = behavior(lb), behavior(lf)
        tr = full["trace_by_task"].get(i, [])
        g = collections.Counter(x for t in tr for x in t["gates"])
        notes = sum(bool(t.get("repeat_note")) for t in tr)
        eb, ef = base["examples"][i], full["examples"][i]
        what = []
        if g:
            what.append("rejected " + ", ".join(f"{n}× {k}" for k, n in g.items()))
        if notes:
            what.append(f"{notes} loop notes")
        out.append(
            f"- **Task {i}** ({lb['task_name'].replace('BabyAI-', '').replace('-v0', '')}, "
            f"{eb['difficulty']}; goal: *{lb['goal']}*): progress {eb['progress']:.2f} → "
            f"{ef['progress']:.2f}, steps {eb['steps']} → {ef['steps']}. Baseline: "
            f"{bb['not_recognized']} unrecognized actions, {bb['revisited_view']} cycling steps, "
            f"longest same-action run {bb['longest_same_action']}. Harness: "
            f"{bf['not_recognized']} unrecognized, {bf['revisited_view']} cycling; "
            + ("; ".join(what) if what else
               "no rejections or loop notes, so any change came from the always-on context (C) "
               "and state summary (S)") + ".")
    return "\n".join(out)


def curve_figure(base, full, out_png):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
    for ax, diff in zip(axes, (None, "easy", "hard")):
        for arm, label, style in ((base, "baseline", "--"), (full, "full harness", "-")):
            ids = [i for i in arm["summary"]["ids"]
                   if diff is None or arm["examples"][i]["difficulty"] == diff]
            curves = [progress_curve(arm["logs"][i], arm["examples"][i]["success"]) for i in ids]
            m = [mean(c[t] for c in curves) for t in range(MAX_STEPS)]
            ax.plot(range(1, MAX_STEPS + 1), m, style, label=f"{label}")
        ax.set_title({None: "all tasks", "easy": "easy tasks", "hard": "hard tasks"}[diff]
                     + f" (n={len(ids)})")
        ax.set_xlabel("step")
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("mean progress rate")
    axes[0].legend()
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    plt.close(fig)


def curve_table(base, full, steps=(5, 10, 15, 20, 25, 30)):
    rows = ["| After step | " + " | ".join(str(s) for s in steps) + " |",
            "|---|" + "---|" * len(steps)]
    for arm, label in ((base, "Baseline"), (full, "Full harness")):
        curves = [progress_curve(arm["logs"][i], arm["examples"][i]["success"])
                  for i in arm["summary"]["ids"]]
        rows.append(f"| {label} | " + " | ".join(pct(mean(c[s - 1] for c in curves)) for s in steps) + " |")
    return "\n".join(rows)


def ablation(full_ref, loos):
    sf = full_ref["summary"]
    out = ["| Configuration | Progress (%) | Success (%) | Grounding (%) | Progress change vs full |",
           "|---|---|---|---|---|",
           f"| full | {pct(sf['progress_rate'])} | {pct(sf['success_rate'])} | {pct(sf['grounding_acc'])} | — |"]
    for arm in loos:
        s = arm["summary"]
        if s["ids"] != sf["ids"]:
            continue
        out.append(f"| {s['config']}{' (no pickup rewrite)' if not s['settings'].get('quirk_rewrite', True) else ''} | "
                   f"{pct(s['progress_rate'])} | {pct(s['success_rate'])} | {pct(s['grounding_acc'])} | "
                   f"{100 * (s['progress_rate'] - sf['progress_rate']):+.1f} pts |")
    return "\n".join(out)


def reproduction(specs):
    from check_reproduction import published
    out = ["| Our run | Prompt format | Tasks | Progress: published → ours | Success: published → ours | Same success outcome |",
           "|---|---|---|---|---|---|"]
    for spec in specs:
        d, model_dir = spec.rsplit(":", 1)
        arm = load(d)
        s = arm["summary"]
        pub = published(model_dir, s["env"])
        ids = s["ids"]
        pp = mean(pub[i]["progress"] for i in ids)
        ps = mean(float(pub[i]["success"]) for i in ids)
        same = sum(pub[i]["success"] == arm["examples"][i]["success"] for i in ids)
        out.append(f"| {s['model']} | {s['settings'].get('prompt_format', 'chat')} | {len(ids)} | "
                   f"{pct(pp)} → {pct(s['progress_rate'])} | {pct(ps)} → {pct(s['success_rate'])} | "
                   f"{same}/{len(ids)} |")
    return "\n".join(out)


# ---------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base", required=True)
    p.add_argument("--full", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--loo-full", default=None)
    p.add_argument("--loo", nargs="*", default=[])
    p.add_argument("--repro", nargs="*", default=[])
    args = p.parse_args()

    base, full = load(args.base), load(args.full)
    if base["summary"]["ids"] != full["summary"]["ids"]:
        sys.exit("NOT COMPARABLE: different task ids")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    curve_figure(base, full, out / "progress_by_step.png")

    s = base["summary"]
    better, worse, gained, lost = per_task(base, full)
    n = len(s["ids"])
    md = [f"# Baseline vs. harness — {s['model']} on AgentBoard {s['env']}",
          "",
          f"{n} tasks ({s['n_easy']} easy, {s['n_hard']} hard). One run per configuration, temperature "
          f"{s['settings']['llm']['temperature']}, {s['settings']['run']['max_num_steps']} steps per task, "
          f"prompt format `{s['settings'].get('prompt_format', 'chat')}`. The baseline is AgentBoard's own "
          "VanillaAgent; the full harness is the same agent with all components on.",
          "",
          "## Main result", "", headline(base, full), "",
          f"Per task: progress higher with the harness on **{len(better)}**, lower on **{len(worse)}**, "
          f"unchanged on {n - len(better) - len(worse)}. Newly solved: {len(gained)}; "
          f"no longer solved: {len(lost)}. Exact two-sided sign test on the tasks whose progress changed: "
          f"p = {sign_test_p(len(better), len(worse)):.3g}.",
          "",
          "## How far the agent gets, step by step", "",
          "Mean progress rate after each step (a task that is completed stays at 1.0).", "",
          curve_table(base, full), "",
          "![progress by step](progress_by_step.png)", "",
          "## What the steps were spent on", "",
          "Counted from AgentBoard's trajectories (the environment's own observations).", "",
          failure_modes(base, full), "",
          "## What the harness did", "",
          mechanisms(full), "",
          "## By BabyAI level", "", by_level(base, full), "",
          "## Tasks where the harness helped", "", task_stories(base, full, better) or "_None._", "",
          "## Tasks where the harness hurt", "", task_stories(base, full, worse) or "_None._", ""]
    if args.loo_full and args.loo:
        md += ["## Which component does the work (leave-one-out, development subset)", "",
               "Each row removes one component from the full harness. A drop means that component "
               "was contributing.", "",
               ablation(load(args.loo_full), [load(d) for d in args.loo]), ""]
    if args.repro:
        md += ["## Reproduction check against AgentBoard's published results", "",
               "Our baseline with the same model AgentBoard published per-task results for.", "",
               reproduction(args.repro), ""]
    md += ["## Caveats", "",
           "- One run per configuration at temperature 0; no repetitions yet, so run-to-run variance "
           "is not measured.",
           "- Models run 4-bit quantized through Ollama.",
           "- Part of T's effect is correcting a benchmark inconsistency (the instruction says "
           "\"pick up\", the environment only accepts \"pickup\"); see the leave-one-out section for "
           "its separate measurement when available.",
           "- AgentBoard's data has been public since 2024 and may be in the models' training data; "
           "this affects both arms alike."]
    (out / "REPORT.md").write_text("\n".join(md))
    print(f"wrote {out / 'REPORT.md'}")


if __name__ == "__main__":
    main()
