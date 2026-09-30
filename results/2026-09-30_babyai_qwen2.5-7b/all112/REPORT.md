# Baseline vs. harness — qwen2.5:7b on AgentBoard babyai

112 tasks (86 easy, 26 hard). One run per configuration, temperature 0.0, 30 steps per task, prompt format `chat`. The baseline is AgentBoard's own VanillaAgent; the full harness is the same agent with all components on.

## Main result

| Metric | Baseline | Full harness | Change |
|---|---|---|---|
| Success rate (%) | 25.9 | 57.1 | +31.2 pts |
| Progress rate (%) | 41.7 | 66.5 | +24.7 pts |
| Progress, easy tasks (%) | 44.8 | 72.7 | +27.9 pts |
| Progress, hard tasks (%) | 31.7 | 45.9 | +14.2 pts |
| Success, easy tasks (%) | 31.4 | 66.3 | +34.9 pts |
| Success, hard tasks (%) | 7.7 | 26.9 | +19.2 pts |
| Grounding accuracy (%) | 59.6 | 90.9 | +31.3 pts |
| Mean steps per task | 24.6 | 17.1 | -7.5 |
| Model calls | 2751 | 2292 | -459 |
| Prompt tokens (M) | 5.19 | 4.08 | -1.11 |
| Wall-clock (min) | 55 | 87 | |

Per task: progress higher with the harness on **53**, lower on **8**, unchanged on 51. Newly solved: 36; no longer solved: 1. Exact two-sided sign test on the tasks whose progress changed: p = 2.99e-09.

## How far the agent gets, step by step

Mean progress rate after each step (a task that is completed stays at 1.0).

| After step | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| Baseline | 26.2 | 33.4 | 36.5 | 38.9 | 41.1 | 41.7 |
| Full harness | 46.7 | 55.7 | 60.8 | 62.8 | 64.4 | 66.5 |

![progress by step](progress_by_step.png)

## What the steps were spent on

Counted from AgentBoard's trajectories (the environment's own observations).

| What the agent's steps went to | Baseline | Full harness |
|---|---|---|
| Steps taken (total) | 2751 | 1912 |
| Actions the environment did not recognize | 1187 (43.1% of steps) | 150 (7.8% of steps) |
| Actions the environment refused ("You cannot…") | 6 (0.2% of steps) | 38 (2.0% of steps) |
| Walked into a wall | 23 (0.8% of steps) | 57 (3.0% of steps) |
| Asked for the valid-action list | 36 (1.3% of steps) | 2 (0.1% of steps) |
| Returned to a view seen in the last 6 steps (cycling) | 760 (27.6% of steps) | 480 (25.1% of steps) |
| Longest run of the same action, mean over tasks | 6.1 | 2.3 |

## What the harness did

| Mechanism | Count |
|---|---|
| Agent steps | 1912 |
| Rejected before execution — L: precondition the environment enforces | 321 |
| Rejected before execution — T: action not in the grammar | 143 |
| Rejected before execution — T: object not in the latest observation | 66 |
| … steps where the model then produced a valid action | 74 |
| … steps where it was still invalid after 2 retries | 150 |
| E: loop notes added to the prompt | 462 |
| T: "pick up" rewritten to the environment's "pickup" | 48 |
| Rejections that were actually valid actions (false positives) | 6 |

## By BabyAI level

| BabyAI level | Tasks | Baseline progress | Full progress | Change |
|---|---|---|---|---|
| PickupDistDebug | 4 | 12.5 | 100.0 | +87.5 |
| PickupLoc | 4 | 0.0 | 75.0 | +75.0 |
| UnlockLocalDist | 4 | 8.3 | 75.0 | +66.7 |
| GoToObjS6 | 4 | 50.0 | 100.0 | +50.0 |
| OpenRedDoor | 4 | 50.0 | 100.0 | +50.0 |
| GoToObjMazeS7 | 4 | 14.6 | 60.4 | +45.8 |
| OpenDoorsOrderN4Debug | 4 | 56.2 | 100.0 | +43.8 |
| GoToRedBallNoDists | 4 | 62.5 | 100.0 | +37.5 |
| OpenRedBlueDoorsDebug | 4 | 62.5 | 100.0 | +37.5 |
| UnlockPickupDist | 4 | 0.0 | 33.3 | +33.3 |
| UnlockToUnlock | 4 | 8.3 | 41.7 | +33.3 |
| GoToObjDoor | 4 | 75.0 | 100.0 | +25.0 |
| OpenDoorLoc | 4 | 50.0 | 75.0 | +25.0 |
| Unlock | 4 | 25.0 | 50.0 | +25.0 |
| BlockedUnlockPickup | 4 | 0.0 | 25.0 | +25.0 |
| Pickup | 4 | 33.3 | 54.2 | +20.8 |
| GoToRedBallGrey | 4 | 87.5 | 100.0 | +12.5 |
| GoToRedBall | 4 | 87.5 | 100.0 | +12.5 |
| GoToLocalS8N7 | 4 | 87.5 | 100.0 | +12.5 |
| UnblockPickup | 4 | 25.0 | 37.5 | +12.5 |
| PickupAbove | 4 | 12.5 | 25.0 | +12.5 |
| GoToImpUnlock | 4 | 22.5 | 25.8 | +3.3 |
| GoToRedBlueBall | 4 | 100.0 | 100.0 | +0.0 |
| GoToDoor | 4 | 100.0 | 100.0 | +0.0 |
| Open | 4 | 25.0 | 16.7 | -8.3 |
| GoToSeqS5R2 | 4 | 66.7 | 56.2 | -10.4 |
| FindObjS7 | 4 | 15.0 | 0.0 | -15.0 |
| KeyCorridorS6R3 | 4 | 31.2 | 10.0 | -21.2 |

## Tasks where the harness helped

- **Task 0** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 4. Baseline: 14 unrecognized actions, 5 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 6** (GoToRedBall, easy; goal: *go to a red ball*): progress 0.50 → 1.00, steps 30 → 2. Baseline: 1 unrecognized actions, 16 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 8** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 13. Baseline: 1 unrecognized actions, 23 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 6 cycling; 6 loop notes.
- **Task 10** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 2. Baseline: 7 unrecognized actions, 14 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 13** (GoToObjS6, easy; goal: *go to the yellow ball*): progress 0.50 → 1.00, steps 30 → 3. Baseline: 15 unrecognized actions, 3 cycling steps, longest same-action run 8. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 14** (GoToObjS6, easy; goal: *go to the yellow box*): progress 0.50 → 1.00, steps 30 → 3. Baseline: 5 unrecognized actions, 15 cycling steps, longest same-action run 4. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 15** (GoToObjS6, easy; goal: *go to the purple ball*): progress 0.00 → 1.00, steps 30 → 1. Baseline: 28 unrecognized actions, 0 cycling steps, longest same-action run 19. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 18** (GoToLocalS8N7, easy; goal: *go to the purple ball*): progress 0.50 → 1.00, steps 30 → 5. Baseline: 11 unrecognized actions, 9 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 20** (GoToObjMazeS7, easy; goal: *go to the red ball*): progress 0.00 → 0.33, steps 30 → 30. Baseline: 0 unrecognized actions, 25 cycling steps, longest same-action run 1. Harness: 0 unrecognized, 12 cycling; 11 loop notes.
- **Task 21** (GoToObjMazeS7, easy; goal: *go to the purple box*): progress 0.00 → 1.00, steps 30 → 1. Baseline: 15 unrecognized actions, 1 cycling steps, longest same-action run 10. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 23** (GoToObjMazeS7, hard; goal: *go to the red key*): progress 0.25 → 0.75, steps 30 → 30. Baseline: 0 unrecognized actions, 17 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 8 cycling; 7 loop notes.
- **Task 25** (GoToImpUnlock, easy; goal: *go to a grey key*): progress 0.33 → 0.67, steps 30 → 24. Baseline: 9 unrecognized actions, 9 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 8 cycling; 7 loop notes.

## Tasks where the harness hurt

- **Task 26** (GoToImpUnlock, hard; goal: *go to the yellow box*): progress 0.40 → 0.20, steps 30 → 30. Baseline: 17 unrecognized actions, 1 cycling steps, longest same-action run 6. Harness: 0 unrecognized, 4 cycling; 4 loop notes.
- **Task 30** (GoToSeqS5R2, hard; goal: *go to the grey box and go to the purple box*): progress 1.00 → 0.25, steps 10 → 30. Baseline: 3 unrecognized actions, 0 cycling steps, longest same-action run 1. Harness: 0 unrecognized, 8 cycling; rejected 1× ungrounded_object; 7 loop notes.
- **Task 45** (Open, easy; goal: *open a green door*): progress 0.50 → 0.00, steps 30 → 30. Baseline: 12 unrecognized actions, 5 cycling steps, longest same-action run 2. Harness: 8 unrecognized, 1 cycling; rejected 1× ungrounded_object, 14× precondition, 10× malformed_action; 1 loop notes.
- **Task 46** (Open, easy; goal: *open a purple door*): progress 0.50 → 0.00, steps 30 → 30. Baseline: 26 unrecognized actions, 1 cycling steps, longest same-action run 19. Harness: 4 unrecognized, 1 cycling; rejected 12× precondition, 7× malformed_action; 1 loop notes.
- **Task 104** (FindObjS7, hard; goal: *pick up the box*): progress 0.60 → 0.00, steps 30 → 30. Baseline: 1 unrecognized actions, 5 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 24 cycling; 20 loop notes.
- **Task 108** (KeyCorridorS6R3, hard; goal: *pick up the ball*): progress 0.25 → 0.00, steps 30 → 30. Baseline: 1 unrecognized actions, 21 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 8 cycling; 9 loop notes.
- **Task 109** (KeyCorridorS6R3, hard; goal: *pick up the ball*): progress 0.20 → 0.00, steps 30 → 30. Baseline: 10 unrecognized actions, 6 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 10 cycling; 10 loop notes.
- **Task 110** (KeyCorridorS6R3, hard; goal: *pick up the ball*): progress 0.60 → 0.20, steps 30 → 30. Baseline: 22 unrecognized actions, 0 cycling steps, longest same-action run 17. Harness: 0 unrecognized, 6 cycling; 7 loop notes.

## Caveats

- One run per configuration at temperature 0; no repetitions yet, so run-to-run variance is not measured.
- Models run 4-bit quantized through Ollama.
- Part of T's effect is correcting a benchmark inconsistency (the instruction says "pick up", the environment only accepts "pickup"); see the leave-one-out section for its separate measurement when available.
- AgentBoard's data has been public since 2024 and may be in the models' training data; this affects both arms alike.