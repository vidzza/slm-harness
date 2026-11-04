"""Keep v5 or fall back to v3, by the rule of sec. 'How the harness is developed':
a change is kept unless repeated runs show it makes the agent worse, i.e. unless the
95% interval of the paired progress difference v5 - v3 lies entirely below zero.
Prints: '<v5|v3> <mean> <lo> <hi> <seeds_v3> <seeds_v5>'."""
import sys

sys.path.insert(0, sys.argv[2] + "/scripts")
from variance_report import bootstrap_diff, load, per_task_mean  # noqa: E402

d = sys.argv[1]
v3, v5 = load(d, "v3"), load(d, "v5")
if len(v3) < 3 or len(v5) < 3:
    print(f"v3 nan nan nan {len(v3)} {len(v5)}")
    sys.exit()
m, lo, hi = bootstrap_diff(per_task_mean(v3, "progress"), per_task_mean(v5, "progress"))
print(f"{'v3' if hi < 0 else 'v5'} {100 * m:+.1f} {100 * lo:+.1f} {100 * hi:+.1f} {len(v3)} {len(v5)}")
