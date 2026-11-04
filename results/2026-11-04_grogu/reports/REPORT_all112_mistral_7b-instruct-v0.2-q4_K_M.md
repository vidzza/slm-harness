# Baseline vs. harness — mistral:7b-instruct-v0.2-q4_K_M on AgentBoard babyai

112 tasks (86 easy, 26 hard). One run per configuration, temperature 0.0, 30 steps per task, prompt format `chat`. The baseline is AgentBoard's own VanillaAgent; the full harness is the same agent with all components on.

## Main result

| Metric | Baseline | Full harness | Change |
|---|---|---|---|
| Success rate (%) | 4.5 | 46.4 | +42.0 pts |
| Progress rate (%) | 8.1 | 62.7 | +54.6 pts |
| Progress, easy tasks (%) | 9.5 | 68.8 | +59.3 pts |
| Progress, hard tasks (%) | 3.3 | 42.4 | +39.1 pts |
| Success, easy tasks (%) | 5.8 | 58.1 | +52.3 pts |
| Success, hard tasks (%) | 0.0 | 7.7 | +7.7 pts |
| Grounding accuracy (%) | 45.7 | 71.1 | +25.4 pts |
| Mean steps per task | 28.8 | 18.7 | -10.0 |
| Model calls | 3223 | 4231 | +1008 |
| Prompt tokens (M) | 7.32 | 7.49 | +0.16 |
| Wall-clock (min) | 79 | 173 | |

Per task: progress higher with the harness on **85**, lower on **1**, unchanged on 26. Newly solved: 47; no longer solved: 0. Exact two-sided sign test on the tasks whose progress changed: p = 2.25e-24.

## How far the agent gets, step by step

Mean progress rate after each step (a task that is completed stays at 1.0).

| After step | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| Baseline | 7.2 | 7.7 | 7.9 | 8.1 | 8.1 | 8.1 |
| Full harness | 41.8 | 47.8 | 56.4 | 59.5 | 61.0 | 62.7 |

![progress by step](progress_by_step.png)

## What the steps were spent on

Counted from AgentBoard's trajectories (the environment's own observations).

| What the agent's steps went to | Baseline | Full harness |
|---|---|---|
| Steps taken (total) | 3223 | 2098 |
| Actions the environment did not recognize | 1776 (55.1% of steps) | 681 (32.5% of steps) |
| Actions the environment refused ("You cannot…") | 3 (0.1% of steps) | 7 (0.3% of steps) |
| Walked into a wall | 14 (0.4% of steps) | 103 (4.9% of steps) |
| Asked for the valid-action list | 1286 (39.9% of steps) | 89 (4.2% of steps) |
| Returned to a view seen in the last 6 steps (cycling) | 1125 (34.9% of steps) | 305 (14.5% of steps) |
| Longest run of the same action, mean over tasks | 14.3 | 2.6 |

## What the harness did

| Mechanism | Count |
|---|---|
| Agent steps | 2098 |
| Rejected before execution — T: object not in the latest observation | 1390 |
| Rejected before execution — T: action not in the grammar | 1041 |
| Rejected before execution — L: precondition the environment enforces | 387 |
| … steps where the model then produced a valid action | 572 |
| … steps where it was still invalid after 2 retries | 685 |
| E: loop notes added to the prompt | 394 |
| T: "pick up" rewritten to the environment's "pickup" | 53 |
| Rejections that were actually valid actions (false positives) | 0 |

## By BabyAI level

| BabyAI level | Tasks | Baseline progress | Full progress | Change |
|---|---|---|---|---|
| GoToRedBallGrey | 4 | 0.0 | 100.0 | +100.0 |
| GoToRedBall | 4 | 0.0 | 100.0 | +100.0 |
| GoToDoor | 4 | 0.0 | 100.0 | +100.0 |
| PickupLoc | 4 | 0.0 | 100.0 | +100.0 |
| GoToRedBlueBall | 4 | 12.5 | 100.0 | +87.5 |
| PickupDistDebug | 4 | 12.5 | 100.0 | +87.5 |
| GoToRedBallNoDists | 4 | 25.0 | 100.0 | +75.0 |
| GoToObjS6 | 4 | 25.0 | 100.0 | +75.0 |
| GoToObjDoor | 4 | 25.0 | 100.0 | +75.0 |
| UnlockLocalDist | 4 | 0.0 | 70.8 | +70.8 |
| OpenRedBlueDoorsDebug | 4 | 0.0 | 62.5 | +62.5 |
| GoToLocalS8N7 | 4 | 25.0 | 75.0 | +50.0 |
| GoToSeqS5R2 | 4 | 25.0 | 75.0 | +50.0 |
| Unlock | 4 | 0.0 | 50.0 | +50.0 |
| UnlockToUnlock | 4 | 0.0 | 45.8 | +45.8 |
| OpenDoorsOrderN4Debug | 4 | 6.2 | 50.0 | +43.8 |
| Open | 4 | 0.0 | 41.7 | +41.7 |
| GoToObjMazeS7 | 4 | 0.0 | 39.6 | +39.6 |
| GoToImpUnlock | 4 | 5.0 | 43.3 | +38.3 |
| OpenRedDoor | 4 | 25.0 | 62.5 | +37.5 |
| Pickup | 4 | 0.0 | 37.5 | +37.5 |
| FindObjS7 | 4 | 16.7 | 45.0 | +28.3 |
| PickupAbove | 4 | 0.0 | 25.0 | +25.0 |
| UnlockPickupDist | 4 | 0.0 | 25.0 | +25.0 |
| BlockedUnlockPickup | 4 | 0.0 | 25.0 | +25.0 |
| KeyCorridorS6R3 | 4 | 10.0 | 35.0 | +25.0 |
| UnblockPickup | 4 | 12.5 | 33.3 | +20.8 |
| OpenDoorLoc | 4 | 0.0 | 12.5 | +12.5 |

## Tasks where the harness helped

- **Task 0** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 2. Baseline: 28 unrecognized actions, 0 cycling steps, longest same-action run 19. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 1** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 2. Baseline: 11 unrecognized actions, 17 cycling steps, longest same-action run 16. Harness: 0 unrecognized, 0 cycling; rejected 1× ungrounded_object.
- **Task 2** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 3. Baseline: 28 unrecognized actions, 1 cycling steps, longest same-action run 16. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 3** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 1. Baseline: 29 unrecognized actions, 0 cycling steps, longest same-action run 23. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 4** (GoToRedBall, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 4. Baseline: 28 unrecognized actions, 0 cycling steps, longest same-action run 19. Harness: 0 unrecognized, 0 cycling; 1 loop notes.
- **Task 5** (GoToRedBall, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 5. Baseline: 30 unrecognized actions, 0 cycling steps, longest same-action run 25. Harness: 0 unrecognized, 0 cycling; rejected 1× ungrounded_object.
- **Task 6** (GoToRedBall, easy; goal: *go to a red ball*): progress 0.00 → 1.00, steps 30 → 2. Baseline: 9 unrecognized actions, 19 cycling steps, longest same-action run 16. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 7** (GoToRedBall, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 1. Baseline: 18 unrecognized actions, 10 cycling steps, longest same-action run 5. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 8** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 4. Baseline: 28 unrecognized actions, 0 cycling steps, longest same-action run 19. Harness: 0 unrecognized, 0 cycling; 1 loop notes.
- **Task 9** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 4. Baseline: 8 unrecognized actions, 19 cycling steps, longest same-action run 11. Harness: 0 unrecognized, 0 cycling; rejected 1× malformed_action.
- **Task 10** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 4. Baseline: 28 unrecognized actions, 1 cycling steps, longest same-action run 18. Harness: 0 unrecognized, 0 cycling; rejected 1× malformed_action.
- **Task 12** (GoToObjS6, easy; goal: *go to the purple box*): progress 0.00 → 1.00, steps 30 → 1. Baseline: 13 unrecognized actions, 14 cycling steps, longest same-action run 6. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).

## Tasks where the harness hurt

- **Task 111** (KeyCorridorS6R3, hard; goal: *pick up the ball*): progress 0.40 → 0.20, steps 30 → 30. Baseline: 22 unrecognized actions, 1 cycling steps, longest same-action run 2. Harness: 7 unrecognized, 3 cycling; rejected 3× malformed_action, 22× ungrounded_object; 5 loop notes.

## Caveats

- One run per configuration at temperature 0; no repetitions yet, so run-to-run variance is not measured.
- Models run 4-bit quantized through Ollama.
- Part of T's effect is correcting a benchmark inconsistency (the instruction says "pick up", the environment only accepts "pickup"); see the leave-one-out section for its separate measurement when available.
- AgentBoard's data has been public since 2024 and may be in the models' training data; this affects both arms alike.