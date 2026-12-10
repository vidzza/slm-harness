# How the final runs were produced on grogu (2026-11-04)

These are the exact scripts that ran the final evaluation on grogu.cs.utep.edu
(2× RTX 3090, no root, Ollama 0.32.5 in userspace). Paths are grogu's and are kept as
they ran; they document provenance and are not meant to run elsewhere unchanged.

| Script | Role |
|---|---|
| `ollama.sh` | start/stop a userspace `ollama serve` on a port (`PORT`, `MAXMODELS`, `KEEPALIVE`); `OLLAMA_NUM_PARALLEL=1` |
| `refine_var.sh` | v5-vs-v3 validation on Qwen2.5-7B (28 tasks, T=0.7, seeds 1–3) |
| `decide.py` | decision rule: keep v5 unless the 95% CI of v5 − v3 lies entirely below 0 |
| `night.sh` | orchestrator: enqueues P0 baselines → waits for the decision → P1 core harness runs → P2 new models (smoke-gated) → P3 Qwen ablation with seeds → P4 new models with seeds; writes the reports |
| `worker.sh` | queue worker v1 (port 11436, `queue.txt`) |
| `worker.sh.v2` | one job per model at a time (`queue2.txt`); Ollama serves one request per model |
| `worker.sh.v3` | + refuses to load a model unless the GPUs have ≥ 8000 MiB free |
| `worker.sh.v4` | + only workers of the same server count as busy (port 11437) |
| `worker.sh.v5` | `PORT` selects the Ollama server; each server has its own busy folder |
| `worker.sh.v6` | + job kind `runnq`: a harness run with `SLM_NO_QUIRK=1` |
| `watchdog.sh` | every 20 s: a model loaded partly on CPU → kill its runs, archive them, re-queue, unload; also unloads idle models |
| `watchdog2.sh`, `watchdog3.sh` | watchdog that also re-queues no-quirk runs; the second watches the server pinned to GPU 0 (port 11438) |
| `noquirk.sh` | harness without the "pick up"/"pickup" correction (`SLM_NO_QUIRK=1`), 4 core models, seeds 1–3 (port 11435) |
| `phi_rerun.sh` | rerun of the Phi-4-mini 112-task baseline, whose first attempt predates the parser fix (8a4d097; 050b927 before the rewrite, see `COMMIT_MAP.md`) and crashed on that bug |
| `interleave.py` | round-robin reorder of the queue by model |

Job line format: `kind|code|model|config|ids|targs|out`.

Every run is checked by `scripts/final_check.py` (all tasks present, one trace record per
step, no failed model call, provenance recorded, same Ollama version and model digest for
both arms of a model). Runs killed for CPU offload or crashed are kept in `night/crashed/`
and never reported.

## Second batch (2026-11-04, evening)

45 more runs with the same frozen harness: the leave-one-out ablation on Llama-3.1-8B
(5 components x 3 seeds), the harness without the benchmark correction for the six newer
models (3 seeds), and all 112 tasks at temperature 0 for the six newer models. Several
Ollama servers sharing both GPUs placed too many models on one GPU, so a server pinned to
GPU 0 (`CUDA_VISIBLE_DEVICES=0`, port 11438) took the remaining jobs, and memory-heavy
jobs were moved to the end of the queue. Every run passed `final_check.py` (146 runs).
