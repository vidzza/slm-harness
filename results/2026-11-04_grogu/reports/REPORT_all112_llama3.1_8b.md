# Baseline vs. harness — llama3.1:8b on AgentBoard babyai

112 tasks (86 easy, 26 hard). One run per configuration, temperature 0.0, 30 steps per task, prompt format `chat`. The baseline is AgentBoard's own VanillaAgent; the full harness is the same agent with all components on.

## Main result

| Metric | Baseline | Full harness | Change |
|---|---|---|---|
| Success rate (%) | 11.6 | 42.9 | +31.2 pts |
| Progress rate (%) | 27.1 | 58.6 | +31.6 pts |
| Progress, easy tasks (%) | 29.8 | 65.9 | +36.1 pts |
| Progress, hard tasks (%) | 17.9 | 34.5 | +16.7 pts |
| Success, easy tasks (%) | 15.1 | 54.6 | +39.5 pts |
| Success, hard tasks (%) | 0.0 | 3.9 | +3.9 pts |
| Grounding accuracy (%) | 75.6 | 96.5 | +20.9 pts |
| Mean steps per task | 27.2 | 19.6 | -7.5 |
| Model calls | 3042 | 2525 | -517 |
| Prompt tokens (M) | 6.33 | 4.57 | -1.76 |
| Wall-clock (min) | 58 | 34 | |

Per task: progress higher with the harness on **56**, lower on **6**, unchanged on 50. Newly solved: 37; no longer solved: 2. Exact two-sided sign test on the tasks whose progress changed: p = 2.97e-11.

## How far the agent gets, step by step

Mean progress rate after each step (a task that is completed stays at 1.0).

| After step | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| Baseline | 19.0 | 22.4 | 25.1 | 26.7 | 26.7 | 27.1 |
| Full harness | 46.5 | 51.8 | 54.7 | 57.4 | 57.6 | 58.6 |

![progress by step](progress_by_step.png)

## What the steps were spent on

Counted from AgentBoard's trajectories (the environment's own observations).

| What the agent's steps went to | Baseline | Full harness |
|---|---|---|
| Steps taken (total) | 3042 | 2197 |
| Actions the environment did not recognize | 318 (10.5% of steps) | 44 (2.0% of steps) |
| Actions the environment refused ("You cannot…") | 4 (0.1% of steps) | 6 (0.3% of steps) |
| Walked into a wall | 413 (13.6% of steps) | 42 (1.9% of steps) |
| Asked for the valid-action list | 36 (1.2% of steps) | 4 (0.2% of steps) |
| Returned to a view seen in the last 6 steps (cycling) | 1760 (57.9% of steps) | 789 (35.9% of steps) |
| Longest run of the same action, mean over tasks | 5.8 | 3.3 |

## What the harness did

| Mechanism | Count |
|---|---|
| Agent steps | 2197 |
| Rejected before execution — T: object not in the latest observation | 211 |
| Rejected before execution — L: precondition the environment enforces | 109 |
| Rejected before execution — T: action not in the grammar | 10 |
| … steps where the model then produced a valid action | 274 |
| … steps where it was still invalid after 2 retries | 2 |
| E: loop notes added to the prompt | 780 |
| T: "pick up" rewritten to the environment's "pickup" | 79 |
| Rejections that were actually valid actions (false positives) | 0 |

## By BabyAI level

| BabyAI level | Tasks | Baseline progress | Full progress | Change |
|---|---|---|---|---|
| GoToRedBallGrey | 4 | 25.0 | 100.0 | +75.0 |
| PickupLoc | 4 | 0.0 | 75.0 | +75.0 |
| PickupDistDebug | 4 | 12.5 | 87.5 | +75.0 |
| GoToRedBall | 4 | 37.5 | 100.0 | +62.5 |
| GoToDoor | 4 | 37.5 | 100.0 | +62.5 |
| GoToObjDoor | 4 | 37.5 | 100.0 | +62.5 |
| GoToSeqS5R2 | 4 | 0.0 | 56.2 | +56.2 |
| GoToLocalS8N7 | 4 | 50.0 | 100.0 | +50.0 |
| GoToRedBlueBall | 4 | 37.5 | 87.5 | +50.0 |
| UnlockLocalDist | 4 | 20.8 | 62.5 | +41.7 |
| PickupAbove | 4 | 12.5 | 50.0 | +37.5 |
| UnlockPickupDist | 4 | 0.0 | 33.3 | +33.3 |
| OpenDoorsOrderN4Debug | 4 | 31.2 | 62.5 | +31.2 |
| BlockedUnlockPickup | 4 | 0.0 | 31.2 | +31.2 |
| GoToImpUnlock | 4 | 12.5 | 42.5 | +30.0 |
| GoToRedBallNoDists | 4 | 75.0 | 100.0 | +25.0 |
| GoToObjS6 | 4 | 75.0 | 100.0 | +25.0 |
| UnblockPickup | 4 | 25.0 | 50.0 | +25.0 |
| UnlockToUnlock | 4 | 20.8 | 45.8 | +25.0 |
| Open | 4 | 8.3 | 20.8 | +12.5 |
| Pickup | 4 | 0.0 | 8.3 | +8.3 |
| GoToObjMazeS7 | 4 | 47.9 | 54.2 | +6.2 |
| OpenDoorLoc | 4 | 50.0 | 50.0 | +0.0 |
| OpenRedBlueDoorsDebug | 4 | 50.0 | 50.0 | +0.0 |
| Unlock | 4 | 12.5 | 12.5 | +0.0 |
| FindObjS7 | 4 | 0.0 | 0.0 | +0.0 |
| KeyCorridorS6R3 | 4 | 16.2 | 11.2 | -5.0 |
| OpenRedDoor | 4 | 62.5 | 50.0 | -12.5 |

## Tasks where the harness helped

- **Task 0** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 16. Baseline: 0 unrecognized actions, 22 cycling steps, longest same-action run 26. Harness: 0 unrecognized, 4 cycling; rejected 1× ungrounded_object; 5 loop notes.
- **Task 1** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 6. Baseline: 0 unrecognized actions, 28 cycling steps, longest same-action run 30. Harness: 0 unrecognized, 1 cycling; 1 loop notes.
- **Task 2** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 4. Baseline: 0 unrecognized actions, 18 cycling steps, longest same-action run 21. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 4** (GoToRedBall, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 9. Baseline: 0 unrecognized actions, 22 cycling steps, longest same-action run 26. Harness: 0 unrecognized, 2 cycling; 3 loop notes.
- **Task 5** (GoToRedBall, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 3. Baseline: 1 unrecognized actions, 26 cycling steps, longest same-action run 25. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 6** (GoToRedBall, easy; goal: *go to a red ball*): progress 0.50 → 1.00, steps 30 → 2. Baseline: 4 unrecognized actions, 7 cycling steps, longest same-action run 5. Harness: 0 unrecognized, 0 cycling; rejected 1× ungrounded_object.
- **Task 8** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 6. Baseline: 2 unrecognized actions, 6 cycling steps, longest same-action run 6. Harness: 0 unrecognized, 0 cycling; 1 loop notes.
- **Task 9** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 2. Baseline: 3 unrecognized actions, 6 cycling steps, longest same-action run 4. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 14** (GoToObjS6, easy; goal: *go to the yellow box*): progress 0.00 → 1.00, steps 30 → 3. Baseline: 0 unrecognized actions, 27 cycling steps, longest same-action run 1. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 16** (GoToLocalS8N7, easy; goal: *go to the yellow ball*): progress 0.00 → 1.00, steps 30 → 15. Baseline: 0 unrecognized actions, 16 cycling steps, longest same-action run 19. Harness: 0 unrecognized, 6 cycling; rejected 1× ungrounded_object; 7 loop notes.
- **Task 17** (GoToLocalS8N7, easy; goal: *go to a grey box*): progress 0.50 → 1.00, steps 30 → 5. Baseline: 0 unrecognized actions, 10 cycling steps, longest same-action run 13. Harness: 0 unrecognized, 1 cycling; rejected 1× ungrounded_object.
- **Task 18** (GoToLocalS8N7, easy; goal: *go to the purple ball*): progress 0.50 → 1.00, steps 30 → 4. Baseline: 0 unrecognized actions, 16 cycling steps, longest same-action run 19. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).

## Tasks where the harness hurt

- **Task 34** (GoToRedBlueBall, easy; goal: *go to the blue ball*): progress 1.00 → 0.50, steps 16 → 30. Baseline: 4 unrecognized actions, 1 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 11 cycling; rejected 6× ungrounded_object; 10 loop notes.
- **Task 49** (OpenRedDoor, easy; goal: *open the red door*): progress 1.00 → 0.50, steps 12 → 30. Baseline: 8 unrecognized actions, 0 cycling steps, longest same-action run 2. Harness: 3 unrecognized, 15 cycling; 15 loop notes.
- **Task 57** (OpenRedBlueDoorsDebug, hard; goal: *open the red door, and open the blue door*): progress 0.75 → 0.50, steps 30 → 30. Baseline: 8 unrecognized actions, 5 cycling steps, longest same-action run 4. Harness: 1 unrecognized, 13 cycling; rejected 4× ungrounded_object; 11 loop notes.
- **Task 81** (PickupAbove, easy; goal: *pick up the green key*): progress 0.50 → 0.00, steps 30 → 30. Baseline: 6 unrecognized actions, 5 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 6 cycling; rejected 2× ungrounded_object; 5 loop notes.
- **Task 90** (UnlockLocalDist, easy; goal: *open the door*): progress 0.33 → 0.00, steps 30 → 30. Baseline: 19 unrecognized actions, 0 cycling steps, longest same-action run 6. Harness: 0 unrecognized, 9 cycling; rejected 10× ungrounded_object; 10 loop notes.
- **Task 110** (KeyCorridorS6R3, hard; goal: *pick up the ball*): progress 0.20 → 0.00, steps 30 → 30. Baseline: 0 unrecognized actions, 23 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 13 cycling; rejected 1× ungrounded_object; 11 loop notes.

## Caveats

- One run per configuration at temperature 0; no repetitions yet, so run-to-run variance is not measured.
- Models run 4-bit quantized through Ollama.
- Part of T's effect is correcting a benchmark inconsistency (the instruction says "pick up", the environment only accepts "pickup"); see the leave-one-out section for its separate measurement when available.
- AgentBoard's data has been public since 2024 and may be in the models' training data; this affects both arms alike.