"""Run one (environment, model, harness configuration) on AgentBoard.

Examples:
    python scripts/run.py --env babyai --model qwen2.5:7b --config baseline --ids 0-27
    python scripts/run.py --env babyai --model qwen2.5:7b --config full --ids 0-27
    python scripts/run.py --env babyai --model qwen2.5:7b --config minus_T --ids 0-27

Output goes to runs/<env>/<model>/<config>/:
    summary.json          success rate, progress rate, grounding, easy/hard, usage
    examples.jsonl        one row per task
    trace.jsonl           one row per agent step, written by the harness (V)
    logs/<env>.jsonl      AgentBoard's own per-task log, including the progress
                          rate after every step
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from slm_harness import agentboard as ab
from slm_harness.config import HarnessConfig
from slm_harness.llm import OllamaLLM
from slm_harness.profiles import babyai

PROFILES = {"babyai": babyai}


def parse_ids(spec, n_total):
    if spec in (None, "all"):
        return list(range(n_total))
    ids = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            ids += list(range(int(a), int(b) + 1))
        else:
            ids.append(int(part))
    return ids


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--env", default="babyai", choices=sorted(ab.ENVS))
    p.add_argument("--model", default="qwen2.5:7b", help="Ollama model tag")
    p.add_argument("--config", default="baseline", help="baseline | full | minus_C|T|E|S|L")
    p.add_argument("--ids", default=None, help="e.g. 0-27 or 0,4,8 (default: all)")
    p.add_argument("--out", default=None)
    p.add_argument("--ctx", type=int, default=8192, help="context window passed to Ollama")
    p.add_argument("--prompt-format", default="chat", choices=["chat", "agentboard"],
                   help="agentboard = exact prompt string of AgentBoard's vLLM wrapper "
                        "(for reproducing published results)")
    args = p.parse_args()

    cfg = HarnessConfig.preset(args.config)
    out = Path(args.out or ROOT / "runs" / args.env / args.model.replace(":", "_") / args.config)
    out.mkdir(parents=True, exist_ok=True)
    for f in ("trace.jsonl", "examples.jsonl"):
        (out / f).unlink(missing_ok=True)

    ab.setup()
    from prompts.prompt_template import prompt_templates   # AgentBoard's templates
    llm = OllamaLLM(model=args.model, context_length=args.ctx, prompt_format=args.prompt_format,
                    templates=prompt_templates, **ab.LLM)
    Agent = __import__("slm_harness.agent", fromlist=["x"]).make_harness_agent_class(
        ab.vanilla_agent_class())
    agent = Agent(llm, cfg, PROFILES[args.env], trace_path=str(out / "trace.jsonl"),
                  **ab.agent_kwargs(args.env))
    task = ab.build_task(args.env, llm, agent, str(out))
    ids = parse_ids(args.ids, len(task.env_configs))

    print(f">>> {args.env} | {args.model} | {cfg.name} | {len(ids)} tasks -> {out}", flush=True)
    t0 = time.time()
    rows = ab.evaluate(task, ids)
    elapsed = time.time() - t0

    with open(out / "examples.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    summary = {
        "env": args.env, "model": args.model, "config": cfg.name, "flags": {
            k: getattr(cfg, k) for k in "ETCSL"},
        "ids": ids, **ab.summarize(rows),
        "llm_calls": llm.calls, "prompt_tokens": llm.prompt_tokens,
        "completion_tokens": llm.completion_tokens, "seconds": round(elapsed, 1),
        "settings": {"llm": ab.LLM, "agent": ab.AGENT, "run": ab.RUN, "num_ctx": args.ctx,
                     "prompt_format": args.prompt_format},
    }
    with open(out / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps({k: summary[k] for k in (
        "n", "success_rate", "progress_rate", "grounding_acc", "mean_steps", "seconds")}, indent=2))


if __name__ == "__main__":
    sys.exit(main())
