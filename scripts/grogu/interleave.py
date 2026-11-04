"""Reorder the pending night queue so consecutive jobs use different models.

Ollama answers one request at a time per model (OLLAMA_NUM_PARALLEL=1), so four
workers on the same model run one after another. Smoke jobs stay first; the rest is
interleaved round-robin by model, keeping each model's own order (and therefore its
priority order). Run under the queue lock: flock queue.lock python3 interleave.py
"""
from collections import OrderedDict
from pathlib import Path

q = Path.home() / "thesis/night/queue.txt"
lines = [l for l in q.read_text().splitlines() if l.strip()]
smokes = [l for l in lines if l.startswith("smoke|")]
groups = OrderedDict()
for l in lines:
    if not l.startswith("smoke|"):
        groups.setdefault(l.split("|")[2], []).append(l)
out = list(smokes)
while any(groups.values()):
    for m in list(groups):
        if groups[m]:
            out.append(groups[m].pop(0))
assert sorted(out) == sorted(lines)
q.write_text("\n".join(out) + "\n")
print(f"{len(out)} jobs; first models: {[l.split('|')[2] for l in out[:8]]}")
