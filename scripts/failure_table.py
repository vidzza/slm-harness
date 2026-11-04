"""Where the steps go, for several models side by side (baseline vs harness).

    python scripts/failure_table.py runs/babyai/final/all112 [t0]

For every <model>/baseline_<run> and <model>/full_<run> pair it counts, from
AgentBoard's own trajectories, the share of steps spent on actions the environment
did not recognize, actions it refused, walking into walls, and returning to a view
seen in the last six steps, plus the share of "go to <object>" actions (goal-directed
movement) and the harness's own activity (rejections, steps still invalid after the
retries, false positives). This is the per-model failure profile used for RQ1.
"""
import collections
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report import behavior, load  # noqa: E402

ROWS = [("Action not recognized", "not_recognized"),
        ("Action refused by the environment", "env_refused"),
        ("Walked into a wall", "bumped_wall"),
        ("Returned to a view seen in the last 6 steps", "revisited_view"),
        ("\"go to <object>\" (goal-directed move)", "goto")]


def profile(run):
    c = collections.Counter()
    for i in run["summary"]["ids"]:
        log = run["logs"][i]
        b = behavior(log)
        b.pop("longest_same_action", None)
        c.update(b)
        c["goto"] += sum((t.get("Action") or "").lower().startswith("go to ")
                         for t in log["trajectory"].values())
    return c


def harness_activity(run):
    tr = run["trace"]
    return {"steps": len(tr),
            "rejected": sum(bool(t["gates"]) for t in tr),
            "unrecovered": sum(t["outcome"] == "unrecovered" for t in tr),
            "false_pos": sum(len(t.get("rejected_but_valid", [])) for t in tr)}


def main(root, run="t0"):
    models = [m for m in sorted(Path(root).iterdir())
              if (m / f"baseline_{run}" / "summary.json").exists()
              and (m / f"full_{run}" / "summary.json").exists()]
    if not models:
        sys.exit(f"no model with baseline_{run} and full_{run} under {root}")
    data = {m.name: (profile(load(m / f"baseline_{run}")), profile(load(m / f"full_{run}")),
                     harness_activity(load(m / f"full_{run}"))) for m in models}
    names = list(data)
    print("Share of steps (%), baseline → harness\n")
    print("| | " + " | ".join(names) + " |")
    print("|---|" + "---|" * len(names))
    for label, k in ROWS:
        cells = []
        for n in names:
            b, f, _ = data[n]
            cells.append(f"{100 * b[k] / b['steps']:.1f} → {100 * f[k] / f['steps']:.1f}")
        print(f"| {label} | " + " | ".join(cells) + " |")
    print("| Steps taken | " + " | ".join(f"{data[n][0]['steps']} → {data[n][1]['steps']}"
                                       for n in names) + " |")
    print("\nHarness activity (harness run)\n")
    print("| | " + " | ".join(names) + " |")
    print("|---|" + "---|" * len(names))
    for label, k in [("Steps where an action was rejected before execution", "rejected"),
                     ("Steps still invalid after 2 retries", "unrecovered"),
                     ("Rejected actions that were valid (false positives)", "false_pos")]:
        print(f"| {label} | " + " | ".join(str(data[n][2][k]) for n in names) + " |")


if __name__ == "__main__":
    main(*sys.argv[1:3])
