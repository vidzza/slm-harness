# Baseline vs. harness — qwen2.5:7b on AgentBoard babyai

112 tasks (86 easy, 26 hard). One run per configuration, temperature 0.0, 30 steps per task, prompt format `chat`. The baseline is AgentBoard's own VanillaAgent; the full harness is the same agent with all components on.

## Main result

| Metric | Baseline | Full harness | Change |
|---|---|---|---|
| Success rate (%) | 25.0 | 59.8 | +34.8 pts |
| Progress rate (%) | 38.4 | 70.7 | +32.3 pts |
| Progress, easy tasks (%) | 42.0 | 77.3 | +35.3 pts |
| Progress, hard tasks (%) | 26.2 | 48.6 | +22.4 pts |
| Success, easy tasks (%) | 30.2 | 69.8 | +39.5 pts |
| Success, hard tasks (%) | 7.7 | 26.9 | +19.2 pts |
| Grounding accuracy (%) | 63.1 | 96.2 | +33.0 pts |
| Mean steps per task | 24.1 | 16.2 | -7.9 |
| Model calls | 2703 | 2217 | -486 |
| Prompt tokens (M) | 5.08 | 4.06 | -1.02 |
| Wall-clock (min) | 31 | 28 | |

Per task: progress higher with the harness on **62**, lower on **6**, unchanged on 44. Newly solved: 41; no longer solved: 2. Exact two-sided sign test on the tasks whose progress changed: p = 8.18e-13.

## How far the agent gets, step by step

Mean progress rate after each step (a task that is completed stays at 1.0).

| After step | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| Baseline | 26.5 | 34.8 | 36.8 | 37.9 | 37.9 | 38.4 |
| Full harness | 49.3 | 58.6 | 64.1 | 66.3 | 68.1 | 70.7 |

![progress by step](progress_by_step.png)

## What the steps were spent on

Counted from AgentBoard's trajectories (the environment's own observations).

| What the agent's steps went to | Baseline | Full harness |
|---|---|---|
| Steps taken (total) | 2703 | 1819 |
| Actions the environment did not recognize | 1034 (38.3% of steps) | 47 (2.6% of steps) |
| Actions the environment refused ("You cannot…") | 8 (0.3% of steps) | 25 (1.4% of steps) |
| Walked into a wall | 28 (1.0% of steps) | 27 (1.5% of steps) |
| Asked for the valid-action list | 37 (1.4% of steps) | 0 (0.0% of steps) |
| Returned to a view seen in the last 6 steps (cycling) | 946 (35.0% of steps) | 434 (23.9% of steps) |
| Longest run of the same action, mean over tasks | 6.7 | 2.2 |

## What the harness did

| Mechanism | Count |
|---|---|
| Agent steps | 1819 |
| Rejected before execution — L: precondition the environment enforces | 373 |
| Rejected before execution — T: object not in the latest observation | 51 |
| Rejected before execution — T: action not in the grammar | 8 |
| … steps where the model then produced a valid action | 256 |
| … steps where it was still invalid after 2 retries | 34 |
| E: loop notes added to the prompt | 439 |
| T: "pick up" rewritten to the environment's "pickup" | 152 |
| Rejections that were actually valid actions (false positives) | 0 |

## By BabyAI level

| BabyAI level | Tasks | Baseline progress | Full progress | Change |
|---|---|---|---|---|
| PickupLoc | 4 | 0.0 | 87.5 | +87.5 |
| PickupDistDebug | 4 | 12.5 | 100.0 | +87.5 |
| UnlockLocalDist | 4 | 8.3 | 91.7 | +83.3 |
| BlockedUnlockPickup | 4 | 0.0 | 68.8 | +68.8 |
| OpenRedDoor | 4 | 50.0 | 100.0 | +50.0 |
| OpenRedBlueDoorsDebug | 4 | 50.0 | 100.0 | +50.0 |
| UnblockPickup | 4 | 25.0 | 75.0 | +50.0 |
| GoToRedBall | 4 | 62.5 | 100.0 | +37.5 |
| GoToRedBallNoDists | 4 | 62.5 | 100.0 | +37.5 |
| GoToObjS6 | 4 | 62.5 | 100.0 | +37.5 |
| PickupAbove | 4 | 12.5 | 50.0 | +37.5 |
| UnlockPickupDist | 4 | 8.3 | 41.7 | +33.3 |
| GoToSeqS5R2 | 4 | 31.2 | 62.5 | +31.2 |
| Open | 4 | 0.0 | 29.2 | +29.2 |
| UnlockToUnlock | 4 | 8.3 | 37.5 | +29.2 |
| GoToRedBallGrey | 4 | 75.0 | 100.0 | +25.0 |
| GoToDoor | 4 | 75.0 | 100.0 | +25.0 |
| GoToObjDoor | 4 | 75.0 | 100.0 | +25.0 |
| Unlock | 4 | 18.8 | 43.8 | +25.0 |
| GoToImpUnlock | 4 | 22.5 | 38.3 | +15.8 |
| GoToRedBlueBall | 4 | 87.5 | 100.0 | +12.5 |
| Pickup | 4 | 33.3 | 45.8 | +12.5 |
| GoToObjMazeS7 | 4 | 33.3 | 41.7 | +8.3 |
| OpenDoorsOrderN4Debug | 4 | 81.2 | 87.5 | +6.2 |
| FindObjS7 | 4 | 0.0 | 5.0 | +5.0 |
| GoToLocalS8N7 | 4 | 100.0 | 100.0 | +0.0 |
| OpenDoorLoc | 4 | 62.5 | 62.5 | +0.0 |
| KeyCorridorS6R3 | 4 | 16.2 | 10.0 | -6.2 |

## Tasks where the harness helped

- **Task 0** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 4. Baseline: 0 unrecognized actions, 28 cycling steps, longest same-action run 1. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 4** (GoToRedBall, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 4. Baseline: 5 unrecognized actions, 7 cycling steps, longest same-action run 4. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 6** (GoToRedBall, easy; goal: *go to a red ball*): progress 0.50 → 1.00, steps 30 → 2. Baseline: 6 unrecognized actions, 12 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 8** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 11. Baseline: 0 unrecognized actions, 26 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 4 cycling; 5 loop notes.
- **Task 10** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 2. Baseline: 17 unrecognized actions, 7 cycling steps, longest same-action run 10. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 13** (GoToObjS6, easy; goal: *go to the yellow ball*): progress 0.50 → 1.00, steps 30 → 3. Baseline: 3 unrecognized actions, 18 cycling steps, longest same-action run 4. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 15** (GoToObjS6, easy; goal: *go to the purple ball*): progress 0.00 → 1.00, steps 30 → 1. Baseline: 1 unrecognized actions, 23 cycling steps, longest same-action run 1. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 20** (GoToObjMazeS7, easy; goal: *go to the red ball*): progress 0.00 → 0.33, steps 30 → 30. Baseline: 0 unrecognized actions, 25 cycling steps, longest same-action run 1. Harness: 0 unrecognized, 15 cycling; 14 loop notes.
- **Task 24** (GoToImpUnlock, hard; goal: *go to a red ball*): progress 0.17 → 0.33, steps 30 → 30. Baseline: 2 unrecognized actions, 16 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 7 cycling; rejected 1× ungrounded_object, 2× precondition; 6 loop notes.
- **Task 25** (GoToImpUnlock, easy; goal: *go to a grey key*): progress 0.33 → 1.00, steps 30 → 6. Baseline: 13 unrecognized actions, 7 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 0 cycling; rejected 1× precondition.
- **Task 28** (GoToSeqS5R2, easy; goal: *go to the red door and go to a green door*): progress 0.00 → 1.00, steps 30 → 3. Baseline: 7 unrecognized actions, 17 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 0 cycling; rejected 1× precondition.
- **Task 30** (GoToSeqS5R2, hard; goal: *go to the grey box and go to the purple box*): progress 0.25 → 0.50, steps 30 → 30. Baseline: 13 unrecognized actions, 10 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 6 cycling; rejected 3× precondition, 1× ungrounded_object; 5 loop notes.

## Tasks where the harness hurt

- **Task 26** (GoToImpUnlock, hard; goal: *go to the yellow box*): progress 0.40 → 0.20, steps 30 → 30. Baseline: 19 unrecognized actions, 0 cycling steps, longest same-action run 16. Harness: 3 unrecognized, 6 cycling; rejected 14× precondition; 7 loop notes.
- **Task 52** (OpenDoorLoc, easy; goal: *open a door behind you*): progress 1.00 → 0.50, steps 17 → 30. Baseline: 4 unrecognized actions, 4 cycling steps, longest same-action run 4. Harness: 1 unrecognized, 8 cycling; rejected 1× precondition; 8 loop notes.
- **Task 63** (OpenDoorsOrderN4Debug, hard; goal: *open the green door and open the grey door*): progress 0.75 → 0.50, steps 30 → 30. Baseline: 19 unrecognized actions, 3 cycling steps, longest same-action run 5. Harness: 5 unrecognized, 11 cycling; rejected 1× precondition; 12 loop notes.
- **Task 65** (Pickup, easy; goal: *pick up a yellow ball*): progress 1.00 → 0.00, steps 13 → 30. Baseline: 1 unrecognized actions, 6 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 3 cycling; rejected 1× precondition; 4 loop notes.
- **Task 83** (PickupAbove, easy; goal: *pick up the green ball*): progress 0.50 → 0.00, steps 30 → 30. Baseline: 14 unrecognized actions, 6 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 11 cycling; 12 loop notes.
- **Task 108** (KeyCorridorS6R3, hard; goal: *pick up the ball*): progress 0.25 → 0.00, steps 30 → 30. Baseline: 2 unrecognized actions, 18 cycling steps, longest same-action run 1. Harness: 0 unrecognized, 8 cycling; 9 loop notes.

## Caveats

- One run per configuration at temperature 0; no repetitions yet, so run-to-run variance is not measured.
- Models run 4-bit quantized through Ollama.
- Part of T's effect is correcting a benchmark inconsistency (the instruction says "pick up", the environment only accepts "pickup"); see the leave-one-out section for its separate measurement when available.
- AgentBoard's data has been public since 2024 and may be in the models' training data; this affects both arms alike.