# slm-harness

A component-wise agent harness for small language models (3–8B parameters),
built to measure **how much of a small model's unreliability on multi-step
tool-use tasks comes from the harness around it rather than from the model
itself**.

This is the research code for the master's thesis *Harness-Based Architectures
for Small Language Model Agents* (Alejandro Rodriguez, University of Texas at El
Paso). It is a research prototype at the pilot stage, not a finished tool.

> **Status (2026-09-29): being rebuilt.** The code in this repository is the
> pilot prototype, which ran on τ²-bench `retail` with Qwen2.5-7B. **τ²-bench is
> no longer used**: its score is binary, its customer is simulated by a second
> language model, and the prototype's checks are hard-coded to that one domain.
> The harness is being rebuilt around [AgentBoard](https://github.com/hkust-nlp/AgentBoard),
> whose *progress rate* shows how far an agent gets inside a task even when it
> fails. The pilot state is tagged `v0.2-tau2-pilot`; its results are kept below
> and in [`results/`](results/) as a record of what was learned.

---

## Idea

A small model that fails an agentic task is usually replaced by a larger one.
This project tests the alternative: keep the model fixed and improve the
software around it. The harness is split into six components, following the
taxonomy of the *Agent Harness for LLM Agents* survey, and each one can be
switched off on its own, so that the effect of the harness can be attributed to
its parts (leave-one-out ablation).

| Component | Role |
|---|---|
| **E** — Execution loop | step limit, repeat detection, termination |
| **T** — Tool registry | argument grounding, tool exposure |
| **C** — Context manager | what goes into the prompt, compaction |
| **S** — State store | persistent workspace / run state |
| **L** — Lifecycle hooks | policy checks, logging |
| **V** — Evaluation interface | trajectory logs (always on) |

## How it plugs into τ²-bench

[τ²-bench](https://github.com/sierra-research/tau2-bench) separates the
environment (tasks, tools, database, scoring) from the agent. `HarnessAgent`
subclasses τ²-bench's own `LLMAgent` and overrides only two methods:

- `system_prompt` — adds operating notes (C) and the exact tool names (T);
- `_generate_next_message` — compaction (C), repeat detection (E), the gate
  layer (T, L, E) and per-turn logging (V).

With every flag off, `HarnessAgent` **is** τ²-bench's stock agent, so the
baseline is not an agent written by us.

```
τ²-bench (tasks, tools, DB, oracle)
   └─ HarnessAgent(LLMAgent)
        ├─ system_prompt           C: operating notes · T: tool names
        └─ _generate_next_message
             ├─ C  compact old tool observations
             ├─ E  repeated call? → add a note
             ├─ generate() ──► model (Ollama, local)
             ├─ check_gates()      T and L inspect the proposed action
             │     └─ rejected → returned to the MODEL as a failed tool result
             │                   → regenerate (≤ 2 retries)
             └─ V  append one JSONL record per turn
```

## What is implemented — and what is not

| | Implemented | Not implemented yet |
|---|---|---|
| **E** | hard step limit; detection of two identical consecutive tool calls + a note to the model; closes the episode after a successful write | planning / re-planning |
| **T** | grounding of emails, order ids and item ids (must appear in an earlier user message or tool result); tool list withdrawn on a retry when the right move is to talk to the user; exact tool names in the prompt | validation of arguments against the tool schemas |
| **C** | fixed operating notes in the system prompt; truncation of old tool observations | memory retrieval |
| **S** | — | **nothing: the flag has no effect**, so `minus_S` is currently identical to `full` |
| **L** | policy-order checks (greet → authenticate → act); no transfer to a human before a lookup | human-in-the-loop gate |
| **V** | one JSONL record per agent turn: action, gates fired, attempts, outcome | per-turn progress measure |

All checks in **T** and **L** are written for the τ²-bench `retail` domain
(tool names and identifier formats are hard-coded). Making them
domain-independent is the next step.

## The gate layer

A gate inspects a proposed action before it reaches the environment.

| Gate | Owner | Fires when |
|---|---|---|
| `post_action_done` | E | a write already succeeded and the model keeps calling tools |
| `first_turn` | L | the first action is a tool call instead of greeting the user |
| `premature_giveup` | L | `transfer_to_human_agents` before any lookup |
| `auth` | L | a write action before a *successful* authentication |
| `guessed_email` | T | authentication with an email the user never wrote |
| `bad_order_id` | T | an order id that no user message or tool result contains |
| `ungrounded_item` | T | an item id (8+ digits) that nothing has shown the agent |

Gates are checked in policy order, so the model is always told about the most
basic violation first.

**Why rejections go to the model, not the user.** The first version replaced a
rejected action with a message to the user. The model never saw an error and
proposed the same action again: in one 103-turn log, 53 turns were the same
rejected email guess. Now a rejection is returned as a *failed tool result*
that says what was wrong and what to do instead, and the model regenerates. When
the right next step is to talk to the user, the retry is generated without the
tool list, so the model cannot reach for a tool again. `recovery_rate` counts
how often a rejection is followed by a valid action.

## Pilot results (τ²-bench, discontinued)

All runs: τ²-bench `retail`, `ollama/qwen2.5:7b` for both the agent and the
simulated user, temperature 0, one trial, 25-step limit. Raw τ²-bench output and
turn logs are in [`results/`](results/). Percentages of turns exclude the fixed
opening greeting that τ²-bench inserts in every conversation.

**Tier 1** = the 20 retail tasks whose reference solution needs exactly one
write action (`scripts/select_tasks.py 1`).

### 6 of the tier-1 tasks (harness before item-id grounding)

| | baseline | full |
|---|---|---|
| tasks solved | 0/6 | **1/6** (task 83) |
| ended at the step limit | 6/6 | 4/6 |
| give-up attempts (% of turns) | 82% | 13% |

### All 20 tier-1 tasks (current harness, with item-id grounding)

| | baseline | full |
|---|---|---|
| tasks solved | **0/20** | **0/20** |
| mean steps | 13.0 | 10.45 |
| ended at the step limit | 20/20 | 11/20 |
| give-up attempts (% of turns) | 186 (78%) | 14 (7%) |
| lookups | 37 | 69 |
| write attempts | 5 | 19 |
| rejected actions → followed by a valid one | — | 107 → 86 (1 unrecovered) |
| successfully authenticated | — | 13/20 |

### What this does and does not show

- The harness **changes behavior consistently**: in both runs the unharnessed
  agent spends most of its turns trying to transfer to a human, and the
  harnessed one investigates and attempts the task instead.
- It **does not yet change task success**. The one success in the 6-task run
  (task 83) did not repeat in the 20-task run, where task 83 never reached a
  write. With one trial per task, the 6-task success should be treated as
  anecdotal.
- The simulated user is the same 7B model. Its mistakes are part of the
  measurement (two runs ended with `user_stop`; one ended when an Ollama
  request timed out after 600 s).

### Known issues found in the pilot

1. **Email-request loop (induced by the harness).** When `guessed_email`
   rejects an invented email, the model's retry asks the user for their email.
   In 12 of the 20 tasks the simulated user never gives one (it authenticates
   by name and zip code instead), and the agent keeps asking: 12 times in task
   36, 9 times in tasks 83 and 105. This is the same kind of problem as the
   original livelock — a correction that points to a step the conversation
   cannot provide — and the rebuild must avoid it.
2. **S is a no-op** (see above).
3. **Retail-specific gates.** The harness cannot yet run on another domain.

## Installation (pilot)

Requires [uv](https://github.com/astral-sh/uv), git, and
[Ollama](https://ollama.com) with the models pulled
(`ollama pull qwen2.5:7b`).

```bash
./scripts/setup_tau2.sh        # clones tau2-bench at a pinned commit into third_party/,
                               # creates .venv (Python 3.12), installs both packages
source .venv/bin/activate
python tests/test_gates.py     # 38 checks, no model or network needed
```

## Running the pilot

```bash
export HARNESS_MODEL=ollama/qwen2.5:7b HARNESS_DOMAIN=retail HARNESS_MAX_STEPS=25
export HARNESS_TASK_IDS=$(python scripts/select_tasks.py 1 2>/dev/null)   # tier 1

python scripts/pilot.py run harness_baseline
python scripts/pilot.py run harness_full
python scripts/pilot.py compare          # refuses to compare runs with different settings
python scripts/report_ab.py              # markdown table incl. behavior breakdown
python scripts/analyze_failures.py       # where in the flow each failed run stopped
python scripts/pilot.py ablate           # all 7 configurations (baseline, full, minus_*)
```

| Variable | Meaning | Default |
|---|---|---|
| `HARNESS_MODEL` | LiteLLM model string | `ollama/qwen2.5:7b` |
| `HARNESS_DOMAIN` | τ²-bench domain | `retail` |
| `HARNESS_TASK_IDS` | comma-separated task ids | — |
| `HARNESS_NUM_TASKS` | first N tasks, if no ids given | `2` |
| `HARNESS_MAX_STEPS` | step limit | `12` |
| `HARNESS_RUNS_DIR` | where summaries and turn logs go | `runs/` |

## Repository layout

```
slm_harness/        the harness: config.py (flags, presets), components.py (mechanisms, gates),
                    agent.py (HarnessAgent)
scripts/            setup, runner, task selection, reports, failure analysis
tests/test_gates.py checks that each flag turns off exactly its own gates, no false positives
results/            raw output of the pilot runs reported above
```

## Next steps

The next version is a rebuild, not an extension of the pilot:

1. Connect AgentBoard to local models served by Ollama and check that its
   stock agent reproduces the published numbers for a model both evaluations
   share (Llama-3 8B).
2. Rebuild the components against AgentBoard's environments, keeping what the
   pilot taught: a rejection must tell the model how to fix the action, a check
   that rejects correct actions is worse than no check, and each component must
   switch off cleanly for the ablation.
3. Compare small models against a larger one (Qwen2.5-14B) on the same tasks,
   then run the ablation.

## References

- τ²-bench / τ-bench — Yao et al., 2024, [arXiv:2406.12045](https://arxiv.org/abs/2406.12045)
- Agent Harness for LLM Agents: A Survey — Meng et al., 2026, [repository](https://github.com/Gloriaameng/Awesome-Agent-Harness)
- AgentBoard — Ma et al., NeurIPS 2024, [arXiv:2401.13178](https://arxiv.org/abs/2401.13178)

No license has been chosen yet; all rights reserved while the repository is private.
