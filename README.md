# slm-harness

A component-wise agent harness for small language models (about 4–9B parameters),
built to measure **how much of a small model's unreliability on multi-step
agentic tasks comes from the harness around it rather than from the model
itself**.

Research code for the master's thesis *Harness-Based Architectures for Small
Language Model Agents* (Alejandro Rodriguez, University of Texas at El Paso).
It is a research prototype under active development.

> **Status (2026-12-10).** Thesis defended (UTEP, December 2026). Final evaluation done with the frozen harness (commit 8a4d097):
> ten small models from seven developers on AgentBoard's BabyAI environment, local models
> through Ollama, all runs on one server. Summary in [Results](#results); raw runs, reports and
> figures in [`results/2026-11-04_grogu/`](results/2026-11-04_grogu/); how to reproduce them in
> [Reproducing the thesis](#reproducing-the-thesis). The earlier τ²-bench
> pilot is discontinued (tag `v0.2-tau2-pilot`, raw outputs in
> [`results/pilot_tau2/`](results/pilot_tau2/)).

---

## Idea

A small model that fails an agentic task is usually replaced by a larger one.
This project keeps the model fixed and changes only the software around it.
The harness is split into components that can each be switched off, so the
effect can be attributed to its parts (leave-one-out ablation), and it is
measured with AgentBoard's **progress rate** — how far an agent gets through a
task's annotated subgoals — not only with success or failure.

## How it plugs into AgentBoard

AgentBoard separates the environment from the agent. At each step the agent
gets a text observation and returns a text action; the environment executes it
and updates the progress rate.

```
AgentBoard (unchanged)                         slm-harness
  data/<env>/test.jsonl   tasks + subgoals       llm.py        Ollama client (local models)
  environment/<env>_env   executes actions       agent.py      HarnessAgent(VanillaAgent)
  tasks/<env>.py          evaluation loop  ◄──── agentboard.py runs AgentBoard's own loop
  agents/VanillaAgent     reference agent        profiles/     facts about each environment
```

AgentBoard is used as a library: its environments, data, evaluation loop and
progress computation run without modification. Two imports are substituted at
load time (`slm_harness/agentboard.py`): the `llm` package, which pulls in
vLLM/torch/deepspeed, is replaced by our Ollama client, and the `tasks`
package `__init__`, which imports every task including the web ones, is
bypassed. The Ollama client appends the same sentence to the system message
that AgentBoard's vLLM wrapper appended when the published results were made.

**The baseline is AgentBoard's own agent.** `HarnessAgent` subclasses
`VanillaAgent`; with every component off it calls `VanillaAgent.run` unchanged.
A test checks that prompts and actions are identical.

## Components

| | What it does | Failure it targets |
|---|---|---|
| **T** tools | Checks each proposed action before it is sent: it must match the environment's action grammar, and any object it names must appear in the latest observation. A rejected action is returned to the model with the reason and the model is asked again (≤ 2 retries); rejections do not consume benchmark steps. Valid actions are sent in canonical spelling. | invented or malformed actions |
| **L** hooks | Preconditions the environment enforces, read from the latest observation and checked before a step is spent: no pick-up while already carrying something; no drop while carrying nothing or with a wall, box, ball or key directly in front; a closed door needs `toggle and go through`; a locked door needs a key of its colour. Same repair path as T. | actions the environment would reject |
| **E** loop | Detects that the agent is going in circles (the current view already appeared in the last six steps, or the same action failed twice) and adds a note asking for an action not yet tried from this view. | loops |
| **S** state | A short state summary before each action: what the agent carries, objects seen, objects visible now, actions that just failed. | losing track of state |
| **C** context | Four operating rules in the system message; history shortened to the first observation and the last eight steps. | long, noisy context |
| **V** trace | One JSONL record per agent step: raw model output, final action, rejections, retries. Always on. | measurement |

Everything specific to an environment lives in `slm_harness/profiles/<env>.py`
(action grammar, how objects are named, preconditions). The mechanisms in
`agent.py` do not mention any environment. So far only the BabyAI profile
exists.

Design rules carried over from the pilot: a rejection must tell the model what
was wrong and what to do instead; a check that rejects correct actions is worse
than no check; each component must switch off cleanly (verified by tests).

## Installation

Requires [uv](https://github.com/astral-sh/uv), git and
[Ollama](https://ollama.com).

```bash
./scripts/setup_agentboard.sh     # AgentBoard at a pinned commit + its data (~1.4 GB), .venv (Python 3.11)
source .venv/bin/activate
python -m pytest -q               # harness tests, no model needed
ollama pull qwen2.5:7b
```

## Running

**Always validate on a small batch first.** `scripts/smoke.py` runs each
configuration on 4 tasks (2 easy, 2 hard) and checks mechanically that the run
is sound: every task finished, every model call returned, the trace is complete,
the baseline rejected nothing, and **no action rejected by the harness was
actually valid** (the environment's valid-action list is read for this check
only; the agent never sees it). It exits with an error if any check fails. Run
the full batch only after it prints `OK`.

```bash
python scripts/smoke.py --model qwen2.5:7b --configs baseline full   # ~10 min
```

```bash
# one configuration on some tasks (ids 0-111 for BabyAI)
python scripts/run.py --env babyai --model qwen2.5:7b --config baseline --ids 0-27
python scripts/run.py --env babyai --model qwen2.5:7b --config full     --ids 0-27
python scripts/run.py --env babyai --model qwen2.5:7b --config minus_T  --ids 0-27

# compare (refuses runs over different tasks)
python scripts/compare.py runs/babyai/qwen2.5_7b/baseline runs/babyai/qwen2.5_7b/full

# check our baseline against AgentBoard's published per-task results
python scripts/check_reproduction.py runs/babyai/mistral7b/dev28_baseline mistral-7b
```

Each run writes `summary.json`, `examples.jsonl` (one row per task),
`trace.jsonl` (one row per agent step) and `logs/<env>.jsonl` (AgentBoard's own
log with the progress rate after every step) to `runs/<env>/<model>/<config>/`.

Settings follow AgentBoard's `eval_configs/main_results_all_tasks.yaml`:
temperature 0, 100 new tokens per step, 30 steps per task, the goal in the
prompt, one in-context example.

## Repository layout

```
slm_harness/       llm.py, agentboard.py, agent.py, config.py, profiles/babyai.py
scripts/           setup_agentboard.sh, smoke.py, run.py, final_check.py (validation of a run),
                   final_report.py, failure_table.py, variance_report.py, compare.py,
                   thesis_figures.py and complexity_tradeoffs.py (tables and figures of the
                   thesis), report.py,
                   check_reproduction.py, dashboard.py, earlier batch scripts,
                   grogu/ (how the final runs were produced on the server)
tests/             test_harness.py, test_llm.py, test_parser.py, test_smoke.py (49 tests)
results/           curated outputs, one folder per batch (2026-11-04_grogu/ = final evaluation;
                   pilot_tau2/ = discontinued τ²-bench pilot)
```

## Reproducing the thesis

Everything the thesis reports comes from the 146 final runs in
[`results/2026-11-04_grogu/`](results/2026-11-04_grogu/): the raw records of every run
(`runs_final.tar.gz`, 5 MB), the reports and the log of the run queue. There are two ways to
reproduce the results.

**A. Regenerate every table and figure from the released runs** (no GPU, a few minutes).

```bash
git clone https://github.com/vidzza/slm-harness.git && cd slm-harness
./scripts/setup_agentboard.sh          # AgentBoard at commit bb7255e + its task data (~1.4 GB) + .venv (Python 3.11)
source .venv/bin/activate
mkdir -p runs/babyai && tar -xzf results/2026-11-04_grogu/runs_final.tar.gz -C runs/babyai
F=runs/babyai/final
T=third_party/AgentBoard/data/babyai/test.jsonl      # subgoals of every task

python scripts/final_check.py $F                                # validates all 146 runs
python scripts/final_report.py $F/all112 --latex                # ten models on all 112 tasks
python scripts/final_report.py $F/dev28 --latex                 # ten models, three sampled runs
python scripts/compare.py $F/all112/qwen2.5_7b/baseline_t0 $F/all112/qwen2.5_7b/full_t0   # grounding, steps, calls
python scripts/failure_table.py $F/all112 t0                    # where the steps go
python scripts/variance_report.py $F/ablation/qwen2.5_7b baseline full minus_T minus_L minus_C minus_S minus_E
python scripts/variance_report.py $F/ablation/llama3.1_8b baseline full minus_T minus_L minus_C minus_S minus_E
python scripts/variance_report.py $F/dev28/olmo2_7b full noquirk    # benchmark correction, one model
python scripts/complexity_tradeoffs.py $F/all112 $T --latex     # by task complexity; time and context
python scripts/complexity_tradeoffs.py $F/all112 $T figures/ --figure
python scripts/thesis_figures.py $F figures/
```

The levels of task complexity are the number of subgoals of each task in AgentBoard's
`test.jsonl`: low 1–2 subgoals (69 tasks), medium 3 (17), high 4–6 (26, AgentBoard's
"hard" tasks).

**B. Run the models again** (one GPU with about 8 GB free per model; a run on all 112 tasks
takes between half an hour and four hours).

1. Install [Ollama](https://ollama.com) 0.32.5 and pull the models by the exact tags below;
   `ollama list` must show the same digests.
2. Validate on four tasks: `python scripts/smoke.py --model <tag> --configs baseline full`
   (it prints `OK` only if every check passes).
3. Run both arms on all 112 tasks at temperature 0, AgentBoard's setting:
   ```bash
   python scripts/run.py --env babyai --model qwen2.5:7b --config baseline --ids 0-111 --out runs/babyai/final/all112/qwen2.5_7b/baseline_t0
   python scripts/run.py --env babyai --model qwen2.5:7b --config full     --ids 0-111 --out runs/babyai/final/all112/qwen2.5_7b/full_t0
   ```
   Sampled runs add `--temperature 0.7 --seed <1|2|3>` on the 28-task subset
   (`--ids 0,4,8,12,16,20,24,28,32,36,40,44,48,52,56,60,64,68,72,76,80,84,88,92,96,100,104,108`,
   the first task of every level); the ablation uses `--config minus_T` (or `minus_L`, `minus_C`,
   `minus_S`, `minus_E`); the run without the benchmark correction sets `SLM_NO_QUIRK=1`.
4. Check the runs with `scripts/final_check.py`, then make the tables as in A.

| Model | Ollama tag | Digest |
|---|---|---|
| Qwen2.5-7B | `qwen2.5:7b` | `845dbda0ea48` |
| Llama-3.1-8B | `llama3.1:8b` | `46e0c10c039e` |
| Phi-4-mini | `phi4-mini` | `78fad5d182a7` |
| Mistral-7B v0.2 | `mistral:7b-instruct-v0.2-q4_K_M` | `eb14864c7427` |
| Qwen3-8B | `qwen3:8b` | `500a1f067a9f` |
| Qwen3.5-9B | `qwen3.5:9b` | `56671c2ab938` |
| Gemma3-4B | `gemma3:4b` | `68ceab7e468a` |
| Gemma4-E4B | `gemma4:e4b` | `dc35e8d9c606` |
| Granite3.3-8B | `granite3.3:8b` | `fd429f23b909` |
| OLMo2-7B | `olmo2:7b` | `4208d3b406db` |

At temperature 0 a run is deterministic on one machine, but a different GPU (or model
file) can change which action the model ranks first, and the episode diverges from there.
New runs therefore reproduce the comparisons (baseline vs. harness on the same machine), not
every individual episode; never mix machines within a comparison. The frozen harness is
commit `8a4d097` (branch `final-v5`); every run records its harness commit, AgentBoard
commit, Ollama version and model digest in `summary.json`. The runs record the commit
identifiers from before the history was rewritten on 2026-12-10 (same files, new
identifiers); [`COMMIT_MAP.md`](COMMIT_MAP.md) gives the published commit for each. How the final runs were scheduled
on the server is in [`scripts/grogu/`](scripts/grogu/).

## Results

**2026-11-04 — final evaluation, frozen harness, 10 models** (all on one server,
2× RTX 3090, Ollama 0.32.5; harness `final-v5`, commit 8a4d097; raw runs, reports and
figures in [`results/2026-11-04_grogu/`](results/2026-11-04_grogu/)). The harness was
developed on Qwen2.5-7B only and frozen before any other model was run.

All 112 BabyAI tasks, temperature 0, one run per configuration:

| Model | Progress, base → harness | Success, base → harness | Tasks up / down |
|---|---|---|---|
| Qwen2.5-7B (development) | 38.4% → 70.7% | 25.0% → 59.8% | 62 / 6 |
| Llama-3.1-8B | 27.1% → 58.6% | 11.6% → 42.9% | 56 / 6 |
| Phi-4-mini | 30.4% → 48.7% | 13.4% → 35.7% | 40 / 2 |
| Mistral-7B v0.2 | 8.1% → 62.7% | 4.5% → 46.4% | 85 / 1 |
| Qwen3-8B | 55.0% → 71.0% | 42.9% → 61.6% | 38 / 12 |
| Qwen3.5-9B | 46.5% → 64.2% | 33.9% → 55.4% | 42 / 10 |
| Gemma3-4B | 37.6% → 63.5% | 25.9% → 48.2% | 56 / 11 |
| Gemma4-E4B | 52.9% → 65.3% | 42.0% → 54.5% | 39 / 17 |
| Granite3.3-8B | 33.1% → 46.6% | 23.2% → 37.5% | 41 / 14 |
| OLMo2-7B | 15.6% → 66.2% | 10.7% → 51.8% | 82 / 0 |

Every gain is significant (sign test). On the 28-task subset with three sampled runs, all ten
models gain +10.2 to +48.6 points of progress, every 95% interval above zero; weaker models
gain more. Without the "pick up"/"pickup" correction the harness still helps seven of the
ten models significantly (not Phi-4-mini, Qwen3-8B, Gemma4-E4B). Ablation with seeds on
Qwen2.5-7B and Llama-3.1-8B: T and S matter for both, E for Llama-3.1-8B; L and C make no
measurable difference. Per solved task the harness needs fewer model calls for nine of the
ten models (not Granite3.3-8B). No valid action was rejected in any harness run. Every run
passed `scripts/final_check.py`. How the runs were produced: [`scripts/grogu/`](scripts/grogu/).

The results below are earlier development runs on a laptop with earlier harness versions;
they are kept as history and as a replication on other hardware.

**2026-09-30 — Qwen2.5-7B on all 112 BabyAI tasks** (one run, temperature 0, harness before the
two corrections described below; full data and
reports in [`results/2026-09-30_babyai_qwen2.5-7b/`](results/2026-09-30_babyai_qwen2.5-7b/)):

| | Baseline (AgentBoard's agent) | Harness |
|---|---|---|
| Progress rate | 41.7% | 66.5% |
| Success rate | 25.9% | 57.1% |
| Actions the environment did not recognize | 43.1% of steps | 7.8% of steps |

Progress higher on 53 tasks, lower on 8 (sign test p = 3e-9). About half of the gain comes from
correcting a benchmark inconsistency ("pick up" in the instruction vs. "pickup" in the
environment): without that correction, on a 28-task subset, progress goes 36.3% → 54.8%
instead of → 71.1%. In that single run the harness hurt exploration-heavy levels (KeyCorridor, FindObj); the later sampled runs do not show this (see the variance results), so it is unresolved.
Leave-one-out: T and C carry most of the effect; L adds nothing measurable. See
`RESUMEN.md` (Spanish) and the two `REPORT.md` files for all tables and caveats.

**2026-10-03 — run-to-run variance** (28 tasks, temperature 0.7, 3 seeds;
[`results/2026-10-03_variance_qwen2.5-7b/`](results/2026-10-03_variance_qwen2.5-7b/)):
baseline 36.9 ± 6.5% progress, harness 70.1 ± 2.3%; difference +33.2 points, 95% interval
[+21.2, +46.1]. The same protocol decides which changes to the harness are kept. Two
corrections (checks use the last real view instead of an error message; "drop <obj>" is sent
as "drop") removed all false rejections with no measurable change in progress (+2.5
[−1.8, +8.5]) and were kept. A loop note listing the actions already tried from the current
view made no difference (+0.0 [−4.5, +4.3]) and was not kept. Run folders are named after
these development states (`v2_*` before the corrections, `v3_*` with them, `v4_*` the
loop-note test).

**2026-10-07 — a second model** (28 tasks, temperature 0, one run each, current harness;
[`results/2026-10-07_models/`](results/2026-10-07_models/)):

| | Progress, without → with harness | Success, without → with harness |
|---|---|---|
| Qwen2.5-7B | 36.3% → 67.9% | 25.0% → 50.0% |
| Llama-3.1-8B | 24.7% → 59.5% | 7.1% → 39.3% |

The harness was developed on Qwen2.5-7B and applied to Llama-3.1-8B unchanged. Each
model is compared only with itself: the same tasks without and with the harness.
Phi-4-mini and Mistral-7B: see the final evaluation above.

**Dashboard.** `python scripts/dashboard.py` writes `dashboard/index.html` and
`dashboard/figures/*.png` from every run under `runs/`: baseline coverage per
(model, tasks, temperature), comparison tables with bootstrap intervals, progress
curves, failure types and per-level changes. AgentBoard's own panel (a W&B web
report) is disabled so that no data leaves the machine. Since 2026-10-04 each
`summary.json` also records the harness commit, AgentBoard commit, Ollama version
and model digest, so a stored baseline can be checked for comparability.

## Next steps

1. A second AgentBoard environment with a different action space (PDDL or ALFWorld), with its
   own profile, to test whether the mechanisms carry over.
2. Generate the profile from tool schemas and learn preconditions from the environment's
   refusals, instead of writing them by hand.
3. Constrained decoding in place of the retries of T.
4. Repeat the ablation on more models, and run Qwen3 and Qwen3.5 with their reasoning section on.

## Known limitations

- Only BabyAI has a profile so far.
- Models run 4-bit quantized through Ollama; AgentBoard's published numbers
  used full-precision models through vLLM with different chat templates. The
  reproduction check measures how much this matters.
- AgentBoard's data has been public since 2024 and may appear in the training
  data of the models we test. This would affect baseline and harness runs of a
  model alike.

## References

- AgentBoard — Ma et al., NeurIPS 2024, [arXiv:2401.13178](https://arxiv.org/abs/2401.13178)
- BabyAI — Chevalier-Boisvert et al., ICLR 2019, [arXiv:1810.08272](https://arxiv.org/abs/1810.08272)
- Agent Harness for LLM Agents: A Survey — Meng et al., 2026, [repository](https://github.com/Gloriaameng/Awesome-Agent-Harness)

No license has been chosen yet; all rights reserved while the repository is private.
