"""Print the baseline-vs-full comparison as a markdown table.

Run: python scripts/report_ab.py
"""
import json, os, sys, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.environ.get("HARNESS_RUNS_DIR", os.path.join(ROOT, "runs"))

def load(name):
    p = os.path.join(RUNS, f"summary_{name}.json")
    return json.load(open(p)) if os.path.exists(p) else None

b, f = load("harness_baseline"), load("harness_full")
if not (b and f):
    sys.exit("Missing summaries. Run both arms first.")

keys = ("model", "domain", "max_steps", "num_tasks_requested", "task_ids")
diffs = [k for k in keys if b.get(k) != f.get(k)]
if diffs:
    sys.exit(f"NOT COMPARABLE: the runs differ in {diffs}")

print(f"**Conditions:** {b['model']} · domain `{b['domain']}` · "
      f"{b['num_sims']} tasks · max_steps {b['max_steps']} · temperature 0\n")

rows = [
    ("pass^1",                  "pass_1"),
    ("mean reward",             "avg_reward"),
    ("mean steps",              "avg_steps"),
    ("hit the step limit",      "hit_step_limit"),
    ("rejected actions",        "gates_total"),
    ("recovered rejections",    "recovered"),
    ("unrecovered rejections",  "deadlocked"),
    ("recovery rate",           "recovery_rate"),
]
w = 26
print(f"| {'metric'.ljust(w)} | baseline | full harness |")
print(f"|{'-'*(w+2)}|----------|--------------|")
for label, k in rows:
    bv = b.get(k); fv = f.get(k)
    bv = "—" if bv is None else bv
    fv = "—" if fv is None else fv
    if k == "hit_step_limit":
        bv, fv = f"{b[k]}/{b['num_sims']}", f"{f[k]}/{f['num_sims']}"
    print(f"| {label.ljust(w)} | {str(bv).ljust(8)} | {str(fv).ljust(12)} |")

# Behavioral breakdown: what the agent actually SPENT its turns on. The aggregate
# step count hides this completely -- both arms can use the same number of steps
# while doing entirely different things with them.
GIVEUP = "transfer_to_human_agents"
LOOKUPS = {"get_order_details", "get_user_details",
           "find_user_id_by_email", "find_user_id_by_name_zip"}
WRITES = {"exchange_delivered_order_items", "modify_pending_order_items",
          "cancel_pending_order", "return_delivered_order_items"}

def behavior(cfg):
    path = os.path.join(RUNS, f"turns_{cfg}.jsonl")
    if not os.path.exists(path):
        return None
    recs = [json.loads(l) for l in open(path)]
    calls = [t["name"] for r in recs for t in r.get("tool_calls", [])]
    return {
        "agent turns": len(recs),
        "give-up attempts": calls.count(GIVEUP),
        "% of turns giving up": f"{calls.count(GIVEUP)/len(recs)*100:.0f}%" if recs else "—",
        "lookups": sum(1 for c in calls if c in LOOKUPS),
        "write attempts": sum(1 for c in calls if c in WRITES),
    }

bb, fb = behavior("baseline"), behavior("full")
if bb and fb:
    print("\n**What the turns were spent on** (hidden by the step count):\n")
    print(f"| {'behavior'.ljust(w)} | baseline | full harness |")
    print(f"|{'-'*(w+2)}|----------|--------------|")
    for k in bb:
        print(f"| {k.ljust(w)} | {str(bb[k]).ljust(8)} | {str(fb[k]).ljust(12)} |")

if f.get("gates_by_name"):
    print("\n**Gates fired (full):** " +
          ", ".join(f"`{k}` {v}" for k, v in sorted(f["gates_by_name"].items(),
                                                    key=lambda x: -x[1])))
print(f"\n**Termination, baseline:** {b.get('termination')}")
print(f"**Termination, full:** {f.get('termination')}")

# per-turn outcome distribution for the full arm
tl = os.path.join(RUNS, "turns_full.jsonl")
if os.path.exists(tl):
    c = collections.Counter(json.loads(l).get("outcome") for l in open(tl))
    print(f"\n**Per-turn outcomes (full):** " +
          ", ".join(f"{k} {v}" for k, v in c.most_common()))
