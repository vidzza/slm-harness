"""Validate a setup on a few tasks before spending hours on a full run.

    python scripts/smoke.py --model qwen2.5:7b                      # baseline + full, 4 tasks
    python scripts/smoke.py --model qwen2.5:7b --configs full minus_T
    python scripts/smoke.py --model mistral:7b-instruct-v0.2-q4_K_M --prompt-format agentboard

Runs each configuration on a small batch (default: 2 easy + 2 hard BabyAI
tasks) and checks mechanically that the run is sound. Exit code 1 if any hard
check fails; warnings do not fail.

Hard checks
  ran        every task finished and was recorded
  model      every model call returned text (server reachable, no timeouts)
  trace      the harness trace has one record per agent step
  baseline   the baseline configuration rejected nothing (it must be VanillaAgent)
  no-false-positives
             no action rejected by T or L was actually valid in the environment.
             The environment's valid-action list is read for this check only;
             the agent never sees it.
Warnings
  malformed  more than half of the actions sent were outside the action grammar
             (usually a prompt-format problem, as with Mistral in chat mode)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import run_one, PROFILES  # noqa: E402

DEFAULT_IDS = [0, 28, 60, 100]    # BabyAI: 0, 28 easy; 60, 100 hard


def check(out_dir, config, profile):
    ex = [json.loads(l) for l in (out_dir / "examples.jsonl").read_text().splitlines()]
    tr = [json.loads(l) for l in (out_dir / "trace.jsonl").read_text().splitlines()]
    summary = json.loads((out_dir / "summary.json").read_text())
    results = []

    def add(name, ok, detail, hard=True):
        results.append((name, "PASS" if ok else ("FAIL" if hard else "WARN"), detail))

    add("ran", len(ex) == len(summary["ids"]), f"{len(ex)}/{len(summary['ids'])} tasks")
    bad_llm = sum(not t.get("llm_ok", True) for t in tr)
    add("model", bad_llm == 0, f"{bad_llm} failed model calls")
    steps = sum(e["steps"] for e in ex)
    add("trace", len(tr) == steps, f"{len(tr)} trace records for {steps} agent steps")
    rejected = sum(len(t.get("rejected", [])) for t in tr)
    if config == "baseline":
        add("baseline", rejected == 0, f"{rejected} rejections (must be 0)")
    fps = [(t["episode"], t["step"], r) for t in tr for r in t.get("rejected_but_valid", [])]
    detail = f"{len(fps)} of {rejected} rejections were valid actions"
    if fps:
        detail += ": " + "; ".join(f"ep{e} step{s} '{r}'" for e, s, r in fps[:5])
    add("no-false-positives", not fps, detail)
    sent = [t["action"] for t in tr if t.get("action")]
    malformed = sum(not profile.parse(a)[0] for a in sent)
    add("malformed", malformed <= len(sent) / 2,
        f"{malformed}/{len(sent)} actions sent were outside the grammar", hard=False)
    return results, summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--env", default="babyai")
    p.add_argument("--model", default="qwen2.5:7b")
    p.add_argument("--configs", nargs="+", default=["baseline", "full"])
    p.add_argument("--ids", default=",".join(map(str, DEFAULT_IDS)))
    p.add_argument("--prompt-format", default="chat", choices=["chat", "agentboard"])
    p.add_argument("--temperature", type=float, default=None)
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args()

    ids = [int(i) for i in args.ids.split(",")]
    root = Path(__file__).resolve().parents[1] / "runs" / args.env / args.model.replace(":", "_")
    failed = False
    report = []
    for config in args.configs:
        out, _ = run_one(args.env, args.model, config, ids, root / f"smoke_{config}",
                         prompt_format=args.prompt_format, validate=True,
                         temperature=args.temperature, seed=args.seed)
        results, summary = check(out, config, PROFILES[args.env])
        report.append((config, results, summary))
        failed |= any(status == "FAIL" for _, status, _ in results)

    print(f"\n==== smoke: {args.env} | {args.model} | prompt {args.prompt_format} | "
          f"tasks {ids} ====")
    for config, results, summary in report:
        print(f"\n[{config}]  progress {summary['progress_rate']}  success "
              f"{summary['success_rate']}  ({summary['seconds']}s)")
        for name, status, detail in results:
            print(f"  {status:4}  {name:20} {detail}")
    print("\nRESULT:", "FAIL — fix before a full run" if failed else "OK — safe to run the full batch")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
