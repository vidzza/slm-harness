"""Select tau2-bench tasks by required-action count (the difficulty tier).

The difficulty knob for this study is the number of actions the oracle requires.
Running the first N tasks in file order is not a design: it samples whatever
difficulty happens to sit at the top of the file, which for retail is the hard
end. This script makes tier selection explicit and reproducible.

Usage:
    python harness/select_tasks.py              # show the distribution
    python harness/select_tasks.py 1            # ids of all 1-action tasks
    python harness/select_tasks.py 1 --writes   # only those needing a write
"""
import json, sys, os, collections

DOMAIN = os.environ.get("HARNESS_DOMAIN", "retail")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASKS = os.path.join(ROOT, "external/tau2-bench/data/tau2/domains", DOMAIN, "tasks.json")

WRITES = {"exchange_delivered_order_items", "cancel_pending_order",
          "return_delivered_order_items", "modify_pending_order_items",
          "modify_pending_order_address", "modify_pending_order_payment",
          "modify_user_address"}

tasks = json.load(open(TASKS))

def actions(t):
    return t["evaluation_criteria"].get("actions") or []

if len(sys.argv) < 2:
    print(f"{DOMAIN}: {len(tasks)} tasks\n")
    print("required actions -> how many tasks (the difficulty tiers)")
    c = collections.Counter(len(actions(t)) for t in tasks)
    for k in sorted(c):
        w = sum(1 for t in tasks if len(actions(t)) == k
                and any(a["name"] in WRITES for a in actions(t)))
        print(f"  {k:>2} action(s): {c[k]:>3} tasks   ({w} involve a write)")
    print("\nTier 1 (1 action) is the feasibility tier: the shortest path from")
    print("authenticate -> look up -> act that still exercises the whole flow.")
    sys.exit()

n = int(sys.argv[1])
only_writes = "--writes" in sys.argv
sel = [t for t in tasks if len(actions(t)) == n
       and (not only_writes or any(a["name"] in WRITES for a in actions(t)))]
print(",".join(t["id"] for t in sel))
print(f"\n# {len(sel)} tasks with exactly {n} required action"
      + (" (write actions only)" if only_writes else ""), file=sys.stderr)
for t in sel:
    print(f"#   {t['id']:>4}  {', '.join(a['name'] for a in actions(t))}", file=sys.stderr)
