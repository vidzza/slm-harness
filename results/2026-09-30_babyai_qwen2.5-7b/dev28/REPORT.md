# Baseline vs. harness — qwen2.5:7b on AgentBoard babyai

28 tasks (21 easy, 7 hard). One run per configuration, temperature 0.0, 30 steps per task, prompt format `chat`. The baseline is AgentBoard's own VanillaAgent; the full harness is the same agent with all components on.

## Main result

| Metric | Baseline | Full harness | Change |
|---|---|---|---|
| Success rate (%) | 25.0 | 60.7 | +35.7 pts |
| Progress rate (%) | 36.3 | 71.1 | +34.8 pts |
| Progress, easy tasks (%) | 42.9 | 81.0 | +38.1 pts |
| Progress, hard tasks (%) | 16.7 | 41.7 | +25.0 pts |
| Success, easy tasks (%) | 33.3 | 71.4 | +38.1 pts |
| Success, hard tasks (%) | 0.0 | 28.6 | +28.6 pts |
| Grounding accuracy (%) | 67.2 | 89.0 | +21.8 pts |
| Mean steps per task | 24.8 | 17.4 | -7.5 |
| Model calls | 695 | 602 | -93 |
| Prompt tokens (M) | 1.33 | 1.07 | -0.26 |
| Wall-clock (min) | 15 | 21 | |

Per task: progress higher with the harness on **17**, lower on **1**, unchanged on 10. Newly solved: 10; no longer solved: 0. Exact two-sided sign test on the tasks whose progress changed: p = 0.000145.

## How far the agent gets, step by step

Mean progress rate after each step (a task that is completed stays at 1.0).

| After step | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| Baseline | 22.3 | 25.9 | 26.8 | 32.1 | 36.3 | 36.3 |
| Full harness | 45.2 | 53.9 | 62.2 | 67.6 | 69.3 | 71.1 |

![progress by step](progress_by_step.png)

## What the steps were spent on

Counted from AgentBoard's trajectories (the environment's own observations).

| What the agent's steps went to | Baseline | Full harness |
|---|---|---|
| Steps taken (total) | 695 | 486 |
| Actions the environment did not recognize | 220 (31.7% of steps) | 45 (9.3% of steps) |
| Actions the environment refused ("You cannot…") | 1 (0.1% of steps) | 7 (1.4% of steps) |
| Walked into a wall | 5 (0.7% of steps) | 22 (4.5% of steps) |
| Asked for the valid-action list | 8 (1.2% of steps) | 1 (0.2% of steps) |
| Returned to a view seen in the last 6 steps (cycling) | 286 (41.2% of steps) | 156 (32.1% of steps) |
| Longest run of the same action, mean over tasks | 5.0 | 2.1 |

## What the harness did

| Mechanism | Count |
|---|---|
| Agent steps | 486 |
| Rejected before execution — L: precondition the environment enforces | 95 |
| Rejected before execution — T: action not in the grammar | 44 |
| Rejected before execution — T: object not in the latest observation | 22 |
| … steps where the model then produced a valid action | 24 |
| … steps where it was still invalid after 2 retries | 45 |
| E: loop notes added to the prompt | 144 |
| T: "pick up" rewritten to the environment's "pickup" | 11 |
| Rejections that were actually valid actions (false positives) | not measured in this run |

## By BabyAI level

| BabyAI level | Tasks | Baseline progress | Full progress | Change |
|---|---|---|---|---|
| GoToRedBallNoDists | 1 | 0.0 | 100.0 | +100.0 |
| PickupDistDebug | 1 | 0.0 | 100.0 | +100.0 |
| Unlock | 1 | 0.0 | 100.0 | +100.0 |
| UnlockLocalDist | 1 | 0.0 | 100.0 | +100.0 |
| OpenDoorsOrderN4Debug | 1 | 25.0 | 100.0 | +75.0 |
| UnlockPickupDist | 1 | 0.0 | 66.7 | +66.7 |
| GoToRedBallGrey | 1 | 50.0 | 100.0 | +50.0 |
| OpenRedDoor | 1 | 50.0 | 100.0 | +50.0 |
| OpenDoorLoc | 1 | 50.0 | 100.0 | +50.0 |
| OpenRedBlueDoorsDebug | 1 | 50.0 | 100.0 | +50.0 |
| UnblockPickup | 1 | 50.0 | 100.0 | +50.0 |
| UnlockToUnlock | 1 | 0.0 | 50.0 | +50.0 |
| GoToSeqS5R2 | 1 | 66.7 | 100.0 | +33.3 |
| GoToObjMazeS7 | 1 | 0.0 | 33.3 | +33.3 |
| Open | 1 | 0.0 | 33.3 | +33.3 |
| Pickup | 1 | 33.3 | 66.7 | +33.3 |
| BlockedUnlockPickup | 1 | 0.0 | 25.0 | +25.0 |
| GoToRedBall | 1 | 100.0 | 100.0 | +0.0 |
| GoToObjS6 | 1 | 100.0 | 100.0 | +0.0 |
| GoToLocalS8N7 | 1 | 100.0 | 100.0 | +0.0 |
| GoToImpUnlock | 1 | 16.7 | 16.7 | +0.0 |
| GoToRedBlueBall | 1 | 100.0 | 100.0 | +0.0 |
| GoToDoor | 1 | 100.0 | 100.0 | +0.0 |
| GoToObjDoor | 1 | 100.0 | 100.0 | +0.0 |
| PickupLoc | 1 | 0.0 | 0.0 | +0.0 |
| PickupAbove | 1 | 0.0 | 0.0 | +0.0 |
| FindObjS7 | 1 | 0.0 | 0.0 | +0.0 |
| KeyCorridorS6R3 | 1 | 25.0 | 0.0 | -25.0 |

## Tasks where the harness helped

- **Task 0** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 4. Baseline: 14 unrecognized actions, 5 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 8** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 13. Baseline: 1 unrecognized actions, 23 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 6 cycling; 6 loop notes.
- **Task 20** (GoToObjMazeS7, easy; goal: *go to the red ball*): progress 0.00 → 0.33, steps 30 → 30. Baseline: 0 unrecognized actions, 25 cycling steps, longest same-action run 1. Harness: 0 unrecognized, 12 cycling; 11 loop notes.
- **Task 28** (GoToSeqS5R2, easy; goal: *go to the red door and go to a green door*): progress 0.67 → 1.00, steps 25 → 4. Baseline: 2 unrecognized actions, 18 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 44** (Open, easy; goal: *open a green door*): progress 0.00 → 0.33, steps 30 → 30. Baseline: 0 unrecognized actions, 22 cycling steps, longest same-action run 5. Harness: 3 unrecognized, 10 cycling; rejected 7× precondition, 2× malformed_action, 1× ungrounded_object; 11 loop notes.
- **Task 48** (OpenRedDoor, easy; goal: *open the red door*): progress 0.50 → 1.00, steps 30 → 9. Baseline: 4 unrecognized actions, 22 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 1 cycling; 1 loop notes.
- **Task 52** (OpenDoorLoc, easy; goal: *open a door behind you*): progress 0.50 → 1.00, steps 30 → 21. Baseline: 5 unrecognized actions, 17 cycling steps, longest same-action run 7. Harness: 0 unrecognized, 8 cycling; 8 loop notes.
- **Task 56** (OpenRedBlueDoorsDebug, hard; goal: *open the red door, and open the blue door*): progress 0.50 → 1.00, steps 30 → 18. Baseline: 16 unrecognized actions, 8 cycling steps, longest same-action run 14. Harness: 0 unrecognized, 3 cycling; 4 loop notes.
- **Task 60** (OpenDoorsOrderN4Debug, hard; goal: *open the blue door and open the red door*): progress 0.25 → 1.00, steps 30 → 16. Baseline: 12 unrecognized actions, 13 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 4 cycling; 4 loop notes.
- **Task 64** (Pickup, easy; goal: *pick up a yellow ball*): progress 0.33 → 0.67, steps 30 → 30. Baseline: 5 unrecognized actions, 15 cycling steps, longest same-action run 7. Harness: 7 unrecognized, 5 cycling; rejected 15× precondition, 6× malformed_action, 6× ungrounded_object; 5 loop notes.
- **Task 68** (UnblockPickup, easy; goal: *pick up a red ball*): progress 0.50 → 1.00, steps 30 → 12. Baseline: 12 unrecognized actions, 6 cycling steps, longest same-action run 1. Harness: 0 unrecognized, 6 cycling; rejected 1× ungrounded_object; 5 loop notes.
- **Task 76** (PickupDistDebug, easy; goal: *pick up the red key*): progress 0.00 → 1.00, steps 30 → 2. Baseline: 9 unrecognized actions, 19 cycling steps, longest same-action run 15. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).

## Tasks where the harness hurt

- **Task 108** (KeyCorridorS6R3, hard; goal: *pick up the ball*): progress 0.25 → 0.00, steps 30 → 30. Baseline: 1 unrecognized actions, 21 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 8 cycling; 9 loop notes.

## Which component does the work (leave-one-out, development subset)

Each row removes one component from the full harness. A drop means that component was contributing.

| Configuration | Progress (%) | Success (%) | Grounding (%) | Progress change vs full |
|---|---|---|---|---|
| full | 71.1 | 60.7 | 89.0 | — |
| minus_C | 59.1 | 42.9 | 86.7 | -12.1 pts |
| minus_T | 54.8 | 46.4 | 81.4 | -16.4 pts |
| minus_E | 65.5 | 53.6 | 91.2 | -5.6 pts |
| minus_S | 65.2 | 53.6 | 91.5 | -5.9 pts |
| minus_L | 71.1 | 57.1 | 88.5 | +0.0 pts |
| full (no pickup rewrite) | 54.8 | 46.4 | 82.4 | -16.4 pts |

## Reproduction check against AgentBoard's published results

Our baseline with the same model AgentBoard published per-task results for.

| Our run | Prompt format | Tasks | Progress: published → ours | Success: published → ours | Same success outcome |
|---|---|---|---|---|---|
| mistral:7b-instruct-v0.2-q4_K_M | chat | 28 | 22.0 → 11.3 | 14.3 → 0.0 | 24/28 |
| mistral:7b-instruct-v0.2-q4_K_M | agentboard | 28 | 22.0 → 12.8 | 14.3 → 10.7 | 23/28 |
| mistral:7b-instruct-v0.2-q8_0 | agentboard | 28 | 22.0 → 18.8 | 14.3 → 10.7 | 23/28 |

## Caveats

- One run per configuration at temperature 0; no repetitions yet, so run-to-run variance is not measured.
- Models run 4-bit quantized through Ollama.
- Part of T's effect is correcting a benchmark inconsistency (the instruction says "pick up", the environment only accepts "pickup"); see the leave-one-out section for its separate measurement when available.
- AgentBoard's data has been public since 2024 and may be in the models' training data; this affects both arms alike.