"""Pilot runner: first A/B test of a small model WITH vs WITHOUT the harness,
using tau2-bench tasks against a local Ollama model.

Usage (with the tau2 venv python):
    python harness/pilot.py run harness_baseline
    python harness/pilot.py run harness_full
    python harness/pilot.py compare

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


def _register_agents():
    from tau2.registry import registry
    for name, preset in (("harness_baseline", "baseline"), ("harness_full", "full")):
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
    loops = gates = 0
    if os.path.exists(tl):
        for ln in open(tl):
            d = json.loads(ln)
            loops += 1 if d.get("repeat_detected") else 0
            gates += 1 if d.get("auth_gated") else 0

    summary = {
        "agent": agent_name,
        "model": MODEL,
        "domain": DOMAIN,
        "num_sims": len(sims),
        "avg_reward": round(sum(rewards) / len(rewards), 4) if rewards else 0.0,
        "pass_1": round(successes / len(sims), 4) if sims else 0.0,
        "avg_steps": round(sum(steps) / len(steps), 2) if steps else None,
        "hit_step_limit": term.get("TerminationReason.MAX_STEPS", 0),
        "loops_detected": loops,
        "auth_gates": gates,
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
    cols = ["agent", "pass_1", "avg_reward", "avg_steps", "hit_step_limit",
            "loops_detected", "auth_gates", "num_sims"]
    w = {c: max(len(c), *(len(str(r.get(c, ""))) for r in rows)) for c in cols}
    line = " | ".join(c.ljust(w[c]) for c in cols)
    print("\n" + line)
    print("-" * len(line))
    for r in rows:
        print(" | ".join(str(r.get(c, "")).ljust(w[c]) for c in cols))
    print("\nNote: reward/pass measure end-to-end task success (hard for a 7B on "
          "retail = floor effect).\nhit_step_limit / loops_detected / auth_gates "
          "measure BEHAVIOR: the harness authenticates,\nstops looping, and flails "
          "less — the intended effect, even before reward moves.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "compare"
    if cmd == "run":
        run(sys.argv[2])
    elif cmd == "compare":
        compare()
    else:
        print(__doc__)
