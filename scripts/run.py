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
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from slm_harness import agentboard as ab
from slm_harness.config import HarnessConfig
from slm_harness.llm import OllamaLLM
from slm_harness.profiles import babyai

PROFILES = {"babyai": babyai}
# Ollama server to use; OLLAMA_HOST=127.0.0.1:11435 runs a batch against a second server.
OLLAMA = "http://" + os.environ.get("OLLAMA_HOST", "127.0.0.1:11434").removeprefix("http://")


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


def provenance(model):
    """Which code, server and weights produced a run, so a later run can be
    checked for comparability (a baseline is reusable only if these match)."""
    def sh(*cmd, cwd=ROOT):
        try:
            return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                                  timeout=20).stdout.strip()
        except Exception:
            return None
    def api(path):
        # The server answers even when the ollama CLI is not on PATH
        # (e.g. a non-interactive shell on a machine where it lives in ~/.local).
        try:
            with urllib.request.urlopen(f"{OLLAMA}{path}", timeout=10) as r:
                return json.loads(r.read())
        except Exception:
            return {}
    version = ((sh("ollama", "--version") or "").split() or [None])[-1]
    version = version or api("/api/version").get("version")
    digest = None
    for line in (sh("ollama", "list") or "").splitlines()[1:]:
        parts = line.split()
        if parts and parts[0] == model:
            digest = parts[1]
    if digest is None:
        for m in api("/api/tags").get("models", []):
            if m.get("name") == model or m.get("name") == model + ":latest":
                digest = (m.get("digest") or "")[:12] or None
    return {"harness_commit": sh("git", "rev-parse", "--short", "HEAD"),
            "harness_dirty": bool(sh("git", "status", "--porcelain", "--untracked-files=no")),
            "agentboard_commit": sh("git", "rev-parse", "--short", "HEAD",
                                    cwd=ROOT / "third_party" / "AgentBoard"),
            "ollama_version": version,
            "model_digest": digest,
            "started": time.strftime("%Y-%m-%d %H:%M:%S")}


def run_one(env, model, config, ids=None, out=None, ctx=8192, prompt_format="chat",
            validate=True, temperature=None, seed=0):
    """Run one configuration and write its outputs. Returns (out_dir, summary).

    validate=True (default) lets the trace record, for measurement only,
    whether each action the harness rejected was in fact valid in the
    environment. It does not change what the agent sees or does.
    """
    cfg = HarnessConfig.preset(config)
    out = Path(out or ROOT / "runs" / env / model.replace(":", "_") / config)
    out.mkdir(parents=True, exist_ok=True)
    for f in ("trace.jsonl", "examples.jsonl"):
        (out / f).unlink(missing_ok=True)

    ab.setup()
    from prompts.prompt_template import prompt_templates   # AgentBoard's templates
    llm_args = dict(ab.LLM)
    if temperature is not None:
        llm_args["temperature"] = temperature
    llm = OllamaLLM(model=model, context_length=ctx, prompt_format=prompt_format,
                    templates=prompt_templates, seed=seed, host=OLLAMA, **llm_args)
    Agent = __import__("slm_harness.agent", fromlist=["x"]).make_harness_agent_class(
        ab.vanilla_agent_class())
    agent = Agent(llm, cfg, PROFILES[env], trace_path=str(out / "trace.jsonl"),
                  **ab.agent_kwargs(env))
    task = ab.build_task(env, llm, agent, str(out))
    if validate:
        agent.oracle_valid_actions = ab.watch_env(task)
    ids = parse_ids(ids, len(task.env_configs)) if not isinstance(ids, list) else ids

    prov = provenance(model)
    print(f">>> {env} | {model} | {cfg.name} | {len(ids)} tasks -> {out}", flush=True)
    t0 = time.time()
    rows = ab.evaluate(task, ids)
    elapsed = time.time() - t0

    with open(out / "examples.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    summary = {
        "env": env, "model": model, "config": cfg.name, "flags": {
            k: getattr(cfg, k) for k in "ETCSL"},
        "ids": ids, **ab.summarize(rows),
        "llm_calls": llm.calls, "prompt_tokens": llm.prompt_tokens,
        "completion_tokens": llm.completion_tokens, "seconds": round(elapsed, 1),
        "settings": {"llm": llm_args, "seed": seed, "agent": ab.AGENT, "run": ab.RUN, "num_ctx": ctx,
                     "prompt_format": prompt_format,
                     "quirk_rewrite": bool(getattr(PROFILES[env], "QUIRK_REWRITES", []))},
        "provenance": prov,
    }
    with open(out / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps({k: summary[k] for k in (
        "n", "success_rate", "progress_rate", "grounding_acc", "mean_steps", "seconds")}, indent=2))
    return out, summary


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
    p.add_argument("--temperature", type=float, default=None,
                   help="override AgentBoard's temperature 0 (for repeated sampled runs)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--no-validate", action="store_true",
                   help="do not record whether rejected actions were valid")
    args = p.parse_args()
    run_one(args.env, args.model, args.config, args.ids, args.out, args.ctx, args.prompt_format,
            validate=not args.no_validate, temperature=args.temperature, seed=args.seed)


if __name__ == "__main__":
    sys.exit(main())
