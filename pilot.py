"""Pilot runner: first A/B test of a small model WITH vs WITHOUT the harness,
using tau2-bench tasks against a local Ollama model.

Usage (with the tau2 venv python):
    python harness/pilot.py run harness_baseline   # one configuration
    python harness/pilot.py run harness_full
    python harness/pilot.py compare                # RQ1: baseline vs full
    python harness/pilot.py ablate                 # RQ2: the whole leave-one-out set
    python harness/pilot.py report                 # re-print the ablation table

Env overrides: HARNESS_MODEL, HARNESS_DOMAIN, HARNESS_NUM_TASKS, HARNESS_MAX_STEPS
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from harness.config import HarnessConfig
from harness.agent import make_factory

MODEL = os.environ.get("HARNESS_MODEL", "ollama/qwen2.5-coder:7b")
DOMAIN = os.environ.get("HARNESS_DOMAIN", "retail")
NUM_TASKS = int(os.environ.get("HARNESS_NUM_TASKS", "2"))
MAX_STEPS = int(os.environ.get("HARNESS_MAX_STEPS", "12"))
# Optional: comma-separated specific task ids (e.g. "50,73,75"). Overrides NUM_TASKS.
TASK_IDS = [t.strip() for t in os.environ.get("HARNESS_TASK_IDS", "").split(",") if t.strip()]

RUNS_DIR = os.path.join(HERE, "runs")
os.makedirs(RUNS_DIR, exist_ok=True)


# Every configuration of the ablation is registered as its own tau2 agent:
# baseline + full (RQ1) and the five leave-one-out configs (RQ2).
AGENTS = {f"harness_{p}": p for p in HarnessConfig.ABLATION_SET_NAMES}


def _register_agents():
    from tau2.registry import registry
    for name, preset in AGENTS.items():
        if registry.get_agent_factory(name) is None:
            registry.register_agent_factory(
                make_factory(HarnessConfig.preset(preset), RUNS_DIR), name
            )


def run(agent_name):
    _register_agents()
    import shutil
    from tau2.data_model.simulation import TextRunConfig
    from tau2.run import run_domain
    from tau2.metrics.agent_metrics import compute_metrics, is_successful
    from tau2.utils.utils import DATA_DIR

    tag = ("ids" + "-".join(TASK_IDS)) if TASK_IDS else f"{NUM_TASKS}x{MAX_STEPS}"
    save_to = f"pilot_{agent_name}_{tag}"
    # Always start fresh: remove any prior results so tau2 doesn't prompt to resume.
    prior = DATA_DIR / "simulations" / save_to
    if prior.exists():
        shutil.rmtree(prior, ignore_errors=True)

    # fresh turn-log for this config
    cfg_name = agent_name.replace("harness_", "")
    tl = os.path.join(RUNS_DIR, f"turns_{cfg_name}.jsonl")
    if os.path.exists(tl):
        os.remove(tl)

    config = TextRunConfig(
        domain=DOMAIN,
        agent=agent_name,
        llm_agent=MODEL,
        llm_args_agent={"temperature": 0.0},
        user="user_simulator",
        llm_user=MODEL,
        llm_args_user={"temperature": 0.0},
        task_ids=TASK_IDS or None,
        num_tasks=None if TASK_IDS else NUM_TASKS,
        num_trials=1,
        max_steps=MAX_STEPS,
        max_concurrency=1,
        seed=42,
        auto_resume=False,
        save_to=save_to,
    )
    print(f"\n>>> Running {agent_name}  model={MODEL} domain={DOMAIN} "
          f"tasks={TASK_IDS or NUM_TASKS} max_steps={MAX_STEPS}\n", flush=True)
    results = run_domain(config)

    sims = results.simulations
    rewards = [s.reward_info.reward for s in sims if s.reward_info is not None]
    successes = sum(1 for r in rewards if is_successful(r))
    term = {}
    steps = []
    costs = []
    for s in sims:
        term[str(s.termination_reason)] = term.get(str(s.termination_reason), 0) + 1
        if s.messages is not None:
            steps.append(sum(1 for m in s.messages if getattr(m, "role", None) == "assistant"))
        if s.agent_cost is not None:
            costs.append(s.agent_cost)

    # Behavioral metrics from our own turn log (L/V): loop detections + auth gates.
    cfg_name = agent_name.replace("harness_", "")
    tl = os.path.join(RUNS_DIR, f"turns_{cfg_name}.jsonl")
    loops = 0
    gates_by_name = {}          # how often each gate rejected an action
    outcomes = {}               # clean | recovered | fallback | terminal
    if os.path.exists(tl):
        for ln in open(tl):
            d = json.loads(ln)
            loops += 1 if d.get("repeat_detected") else 0
            for g in d.get("gates_fired", []):
                gates_by_name[g] = gates_by_name.get(g, 0) + 1
            o = d.get("outcome", "clean")
            outcomes[o] = outcomes.get(o, 0) + 1
    gates_total = sum(gates_by_name.values())
    recovered = outcomes.get("recovered", 0)
    deadlocked = outcomes.get("fallback", 0)
    # Recovery rate is the headline v0.2 metric: of the turns where the harness
    # rejected an action, how often did the model then produce a valid one?
    recovery_rate = round(recovered / (recovered + deadlocked), 4) if (recovered + deadlocked) else None

    summary = {
        "agent": agent_name,
        "model": MODEL,
        "domain": DOMAIN,
        "max_steps": MAX_STEPS,
        "task_ids": TASK_IDS or None,
        "num_tasks_requested": None if TASK_IDS else NUM_TASKS,
        "num_sims": len(sims),
        "avg_reward": round(sum(rewards) / len(rewards), 4) if rewards else 0.0,
        "pass_1": round(successes / len(sims), 4) if sims else 0.0,
        "avg_steps": round(sum(steps) / len(steps), 2) if steps else None,
        "hit_step_limit": term.get("TerminationReason.MAX_STEPS", 0),
        "loops_detected": loops,
        "gates_total": gates_total,
        "gates_by_name": gates_by_name,
        "recovered": recovered,
        "deadlocked": deadlocked,
        "recovery_rate": recovery_rate,
        "outcomes": outcomes,
        "avg_agent_cost": round(sum(costs) / len(costs), 6) if costs else 0.0,
        "termination": term,
    }
    with open(os.path.join(RUNS_DIR, f"summary_{agent_name}.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print("\nSUMMARY:", json.dumps(summary, indent=2), flush=True)
    return summary


def compare():
    rows = []
    for agent_name in ("harness_baseline", "harness_full"):
        p = os.path.join(RUNS_DIR, f"summary_{agent_name}.json")
        if os.path.exists(p):
            rows.append(json.load(open(p)))
    if not rows:
        print("No summaries found. Run the two agents first.")
        return

    # Guard: an A/B is only meaningful if both arms ran the SAME conditions.
    # (A stale pair -- baseline on `mock`, full on `retail` -- silently produced a
    # nonsense comparison in v0.1.)
    keys = ("model", "domain", "max_steps", "num_tasks_requested", "task_ids")
    if len(rows) == 2:
        diffs = [k for k in keys if rows[0].get(k) != rows[1].get(k)]
        if diffs:
            print("\n*** NOT COMPARABLE — the two runs used different conditions ***")
            for k in diffs:
                print(f"    {k}: baseline={rows[0].get(k)!r}  full={rows[1].get(k)!r}")
            print("\nRe-run BOTH arms with identical settings before comparing.\n")
            return

    cols = ["agent", "pass_1", "avg_reward", "avg_steps", "hit_step_limit",
            "loops_detected", "gates_total", "recovered", "deadlocked",
            "recovery_rate", "num_sims"]
    w = {c: max(len(c), *(len(str(r.get(c, ""))) for r in rows)) for c in cols}
    line = " | ".join(c.ljust(w[c]) for c in cols)
    print(f"\nConditions: model={rows[0].get('model')} domain={rows[0].get('domain')} "
          f"max_steps={rows[0].get('max_steps')} "
          f"tasks={rows[0].get('task_ids') or rows[0].get('num_tasks_requested')}")
    print("\n" + line)
    print("-" * len(line))
    for r in rows:
        print(" | ".join(str(r.get(c, "")).ljust(w[c]) for c in cols))

    for r in rows:
        if r.get("gates_by_name"):
            print(f"\n{r['agent']} gates: {json.dumps(r['gates_by_name'])}")

    print("\nreward/pass       = end-to-end task success (the RQ1.1 oracle).")
    print("gates_total       = actions the harness rejected.")
    print("recovered         = the model then produced a VALID action (harness corrected it).")
    print("deadlocked        = retry budget spent; fell back to a user-facing message.")
    print("recovery_rate     = recovered / (recovered + deadlocked) -- the v0.2 headline.")


def ablate():
    """Run the full ablation set (RQ1 + RQ2) under one fixed set of conditions."""
    for name in AGENTS:
        print(f"\n{'='*70}\n{name}\n{'='*70}", flush=True)
        run(name)
    ablation_report()


def ablation_report():
    """Marginal contribution of each component: full minus each leave-one-out."""
    rows = {}
    for name in AGENTS:
        p = os.path.join(RUNS_DIR, f"summary_{name}.json")
        if os.path.exists(p):
            rows[name] = json.load(open(p))
    full = rows.get("harness_full")
    base = rows.get("harness_baseline")
    if not full:
        print("No full-harness summary yet; run the ablation first.")
        return

    print("\n=== ABLATION (RQ2): marginal contribution of each component ===")
    print("Each row removes ONE component from the full harness. A DROP vs full")
    print("means that component was carrying the result.\n")
    cols = ["config", "pass_1", "avg_reward", "avg_steps", "recovery_rate", "gates_total"]
    w = {c: max(len(c), 12) for c in cols}
    print(" | ".join(c.ljust(w[c]) for c in cols))
    print("-" * (sum(w.values()) + 3 * (len(cols) - 1)))
    order = ["harness_baseline", "harness_full"] + [
        f"harness_minus_{c}" for c in ("C", "T", "E", "S", "L")
    ]
    for name in order:
        r = rows.get(name)
        if not r:
            continue
        vals = [name.replace("harness_", "")] + [str(r.get(c, "")) for c in cols[1:]]
        print(" | ".join(v.ljust(w[c]) for v, c in zip(vals, cols)))

    if base:
        print(f"\nRQ1 (baseline -> full): pass^1 {base.get('pass_1')} -> {full.get('pass_1')}, "
              f"steps {base.get('avg_steps')} -> {full.get('avg_steps')}")
    print("\nRQ2: compare each minus_X row against full. The larger the degradation,")
    print("the larger that component's marginal contribution.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "compare"
    if cmd == "run":
        run(sys.argv[2])
    elif cmd == "compare":
        compare()
    elif cmd == "ablate":
        ablate()
    elif cmd == "report":
        ablation_report()
    else:
        print(__doc__)
