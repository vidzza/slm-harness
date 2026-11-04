"""Bridge to AgentBoard: run its own evaluation loop with our agent and model.

AgentBoard is used as a library. Its environments, data, task loops and
progress-rate computation run unchanged. Two things are substituted:

- the ``llm`` package, whose __init__ imports vLLM, torch and deepspeed, is
  replaced by a small module that returns our OllamaLLM;
- the ``tasks`` package __init__, which imports every task (web browser,
  WebShop, ...), is bypassed so only the requested task module is imported.

Settings follow AgentBoard's eval_configs/main_results_all_tasks.yaml.
"""
import importlib
import json
import os
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENTBOARD = Path(os.environ.get("AGENTBOARD_DIR", ROOT / "third_party" / "AgentBoard"))

# From eval_configs/main_results_all_tasks.yaml
RUN = {"max_num_steps": 30}
AGENT = {"memory_size": 100, "need_goal": True}
LLM = {"temperature": 0.0, "max_tokens": 100}
ENVS = {
    "babyai": {
        "name": "babyai",
        "seed": 1234,
        "game_level": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18,
                       19, 20, 21, 24, 25, 27, 28, 29, 31, 32],
        "label_path": "data/babyai/test.jsonl",
        "env_num_per_task": 4,
        "check_actions": "check valid actions",
        "check_inventory": "inventory",
        "init_prompt_path": "agentboard/prompts/VanillaAgent/babyai_vanilla_prompt.json",
        "task_module": "babyai",
        "task_class": "EvalBabyai",
    },
}

_ready = False


def setup():
    """Make AgentBoard importable without its heavy optional dependencies."""
    global _ready
    if _ready:
        return
    if not (AGENTBOARD / "agentboard").exists():
        raise SystemExit(f"AgentBoard not found at {AGENTBOARD}. Run scripts/setup_agentboard.sh")
    os.environ.setdefault("PROJECT_PATH", str(AGENTBOARD))
    os.environ.setdefault("WANDB_MODE", "disabled")
    sys.path.insert(0, str(AGENTBOARD / "agentboard"))

    llm_stub = types.ModuleType("llm")
    llm_stub.load_llm = lambda name, config: None   # the task always receives llm=...
    sys.modules["llm"] = llm_stub

    tasks_pkg = types.ModuleType("tasks")
    tasks_pkg.__path__ = [str(AGENTBOARD / "agentboard" / "tasks")]
    sys.modules["tasks"] = tasks_pkg

    import wandb
    wandb.init(mode="disabled")
    _ready = True


def build_task(env_name, llm, agent, log_dir):
    """Instantiate AgentBoard's task class for env_name and give it our agent."""
    setup()
    spec = dict(ENVS[env_name])
    mod = importlib.import_module("tasks." + spec.pop("task_module"))
    cls = getattr(mod, spec.pop("task_class"))
    env_config = {k: (str(AGENTBOARD / v) if k.endswith("_path") else v) for k, v in spec.items()}
    os.makedirs(os.path.join(log_dir, "logs"), exist_ok=True)
    run_config = dict(RUN, log_path=log_dir,
                      baseline_dir=str(AGENTBOARD / "data" / "baseline_results"))
    agent_config = dict(AGENT, name="VanillaAgent",
                        init_prompt_path=env_config["init_prompt_path"],
                        check_actions=env_config["check_actions"],
                        check_inventory=env_config["check_inventory"])
    task = cls.from_config(run_config, {"name": "ollama"}, agent_config, env_config, llm=llm)
    task.agent = agent          # replace the VanillaAgent the task built
    return task


def watch_env(task):
    """Keep a reference to the environment each episode creates.

    Measurement only: the validator uses it to check whether an action the
    harness rejected was in fact valid (a false positive). The agent never
    sees it.
    """
    mod = sys.modules[type(task).__module__]
    original = mod.load_environment
    holder = {"env": None}

    def wrapped(name, config):
        holder["env"] = original(name, config)
        return holder["env"]
    mod.load_environment = wrapped

    def valid_actions():
        env = holder["env"]
        return set(env._get_action_space()) if env is not None else None
    return valid_actions


def parse_action_fixed(self, action):
    """AgentBoard's VanillaAgent.action_parser_for_special_llms with one crash fixed.

    In the original, the loop variable `action_temp` (the list of lines) is
    reassigned to a string when a line such as "Action:" has nothing after the
    colon; on the next line containing "next action:" the call
    `action_temp.index(act)` then raises ValueError and stops the whole
    evaluation (seen once, with Mistral-7B, on 2026-11-04). Here the candidate
    gets its own name; every output that did not crash is parsed exactly as
    before (tests/test_parser.py checks this on recorded model outputs).
    """
    origin_action = action
    if 'action' in action.lower():
        lines = action.split('\n')
        for act in lines:
            if "next action" in act and ':' in act:
                idx = lines.index(act)
                while idx + 1 < len(lines):
                    if lines[idx + 1]:
                        action = lines[idx + 1]
                        break
                    idx += 1
            if act.split(':')[0].lower().endswith('with action input'):
                action = act
                break
            if 'action' in act.lower() and ':' in act:
                cand = ':'.join(act.split(':')[1:])
                if cand != "":
                    action = cand
                    break
            if 'action' in act.lower() and 'is to' in act:
                cand = act.split('is to')[1]
                if cand != "":
                    action = cand
                    break
    if action.strip() == "":
        action = origin_action.split('\n')[0]
    action = action.strip()
    action = action.strip("'/")
    action = action.split('\n')[0]
    return action


def vanilla_agent_class():
    setup()
    from agents.vanilla_agent import VanillaAgent
    if VanillaAgent.action_parser_for_special_llms is not parse_action_fixed:
        VanillaAgent._original_action_parser = VanillaAgent.action_parser_for_special_llms
        VanillaAgent.action_parser_for_special_llms = parse_action_fixed
    return VanillaAgent


def agent_kwargs(env_name):
    spec = ENVS[env_name]
    return dict(memory_size=AGENT["memory_size"], need_goal=AGENT["need_goal"],
                init_prompt_path=str(AGENTBOARD / spec["init_prompt_path"]),
                check_actions=spec["check_actions"],
                check_inventory=spec["check_inventory"])


def evaluate(task, ids):
    """AgentBoard's evaluate(), restricted to the given example ids.

    Per example it calls the task's own evaluate_env(id), exactly as
    task.evaluate() does, and aggregates the same way.
    """
    rows = []
    for i in ids:
        out = task.evaluate_env(i)
        success, progress, steps, grounding = out[0], out[1], out[2], out[3]
        rows.append({"id": i, "success": bool(success), "progress": float(progress),
                     "steps": int(steps), "grounding_acc": float(grounding),
                     "difficulty": task.env_configs[i]["difficulty"]})
        print(f"  example {i:>3}  success={success!s:5}  progress={progress:.2f}  steps={steps}",
              flush=True)
    return rows


def summarize(rows):
    def mean(xs):
        return round(sum(xs) / len(xs), 4) if xs else None
    out = {"n": len(rows),
           "success_rate": mean([r["success"] for r in rows]),
           "progress_rate": mean([r["progress"] for r in rows]),
           "grounding_acc": mean([r["grounding_acc"] for r in rows]),
           "mean_steps": mean([r["steps"] for r in rows])}
    for d in ("easy", "hard"):
        sub = [r for r in rows if r["difficulty"] == d]
        out[f"n_{d}"] = len(sub)
        out[f"success_rate_{d}"] = mean([r["success"] for r in sub])
        out[f"progress_rate_{d}"] = mean([r["progress"] for r in sub])
    return out


def published(model_dir, env_name):
    """Published AgentBoard result for a model, if its directory is in the data."""
    p = AGENTBOARD / "data" / "baseline_results" / model_dir / "all_results.txt"
    if not p.exists():
        return None
    for line in open(p):
        d = json.loads(line)
        if d.get("task_name") == env_name:
            return d
    return None
