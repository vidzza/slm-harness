"""Where do failed runs actually break? Reads tau2 simulation output.

The aggregate reward says only that a task failed. This locates the failure on
the required flow (authenticate -> look up -> write) and, for write failures,
groups the tool errors by kind. That is what decides which component to work on
next, so it belongs in the protocol rather than in ad-hoc debugging.

Usage: python harness/analyze_failures.py [<simulation dir name>]
"""
import json, sys, os, glob, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIMS = os.path.join(ROOT, "external/tau2-bench/data/simulations")

WRITE_PREFIXES = ("return_", "cancel_", "exchange_", "modify_")
AUTH_PREFIX = "find_user_id"
LOOKUPS = {"get_order_details", "get_user_details", "get_product_details"}

target = sys.argv[1] if len(sys.argv) > 1 else None
dirs = sorted(glob.glob(os.path.join(SIMS, target or "pilot_harness_full*")),
              key=os.path.getmtime, reverse=True)
if not dirs:
    sys.exit("No simulation output found.")
files = glob.glob(os.path.join(dirs[0], "*.json"))
if not files:
    sys.exit(f"No results in {dirs[0]}")
print(f"# {os.path.basename(dirs[0])}\n")

sims = json.load(open(files[0])).get("simulations", [])
stage = collections.Counter()
errors = collections.Counter()
rows = []

for s in sims:
    reward = (s.get("reward_info") or {}).get("reward") or 0.0
    msgs = s["messages"]
    calls = [t["name"] for m in msgs for t in (m.get("tool_calls") or [])]
    authed = any(c.startswith(AUTH_PREFIX) for c in calls)
    looked = any(c in LOOKUPS for c in calls)
    writes = [c for c in calls if c.startswith(WRITE_PREFIXES)]

    if reward:
        where = "solved"
    elif not authed:
        where = "never authenticated"
    elif not looked:
        where = "authenticated, never looked up"
    elif not writes:
        where = "looked up, never attempted the write"
    else:
        where = "attempted the write, arguments wrong"
    stage[where] += 1
    rows.append((s.get("task_id"), reward, authed, looked, len(writes),
                 str(s.get("termination_reason")), where))

    # group the tool errors returned to write attempts
    for i, m in enumerate(msgs):
        for t in (m.get("tool_calls") or []):
            if t["name"].startswith(WRITE_PREFIXES):
                for nxt in msgs[i+1:i+3]:
                    if nxt.get("role") == "tool":
                        c = nxt.get("content") or ""
                        if c.startswith("Error"):
                            errors[c.split("\n")[0][:70]] += 1
                        break

print(f"{'task':<6} {'reward':>6}  {'auth':<5} {'lookup':<7} {'writes':>6}  {'termination':<12} where it broke")
for tid, r, a, l, w, term, where in rows:
    print(f"{tid:<6} {r:>6.1f}  {'yes' if a else 'no':<5} {'yes' if l else 'no':<7} "
          f"{w:>6}  {term.replace('TerminationReason.',''):<12} {where}")

print("\n## Where runs break")
for k, v in stage.most_common():
    print(f"  {v:>3}  {k}")

if errors:
    print("\n## Tool errors returned to write attempts")
    for e, n in errors.most_common():
        print(f"  {n:>3}x  {e}")
