# Baseline vs. harness — phi4-mini on AgentBoard babyai

112 tasks (86 easy, 26 hard). One run per configuration, temperature 0.0, 30 steps per task, prompt format `chat`. The baseline is AgentBoard's own VanillaAgent; the full harness is the same agent with all components on.

## Main result

| Metric | Baseline | Full harness | Change |
|---|---|---|---|
| Success rate (%) | 13.4 | 35.7 | +22.3 pts |
| Progress rate (%) | 30.4 | 48.7 | +18.3 pts |
| Progress, easy tasks (%) | 35.1 | 55.4 | +20.4 pts |
| Progress, hard tasks (%) | 14.7 | 26.4 | +11.6 pts |
| Success, easy tasks (%) | 17.4 | 45.4 | +27.9 pts |
| Success, hard tasks (%) | 0.0 | 3.9 | +3.9 pts |
| Grounding accuracy (%) | 62.9 | 83.8 | +20.9 pts |
| Mean steps per task | 27.3 | 21.9 | -5.4 |
| Model calls | 3058 | 3737 | +679 |
| Prompt tokens (M) | 6.18 | 6.79 | +0.61 |
| Wall-clock (min) | 216 | 215 | |

Per task: progress higher with the harness on **40**, lower on **2**, unchanged on 70. Newly solved: 27; no longer solved: 2. Exact two-sided sign test on the tasks whose progress changed: p = 4.11e-10.

## How far the agent gets, step by step

Mean progress rate after each step (a task that is completed stays at 1.0).

| After step | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| Baseline | 15.0 | 22.1 | 26.5 | 28.6 | 28.6 | 30.4 |
| Full harness | 33.6 | 42.8 | 45.4 | 46.5 | 47.1 | 48.7 |

![progress by step](progress_by_step.png)

## What the steps were spent on

Counted from AgentBoard's trajectories (the environment's own observations).

| What the agent's steps went to | Baseline | Full harness |
|---|---|---|
| Steps taken (total) | 3058 | 2448 |
| Actions the environment did not recognize | 1006 (32.9% of steps) | 225 (9.2% of steps) |
| Actions the environment refused ("You cannot…") | 3 (0.1% of steps) | 6 (0.2% of steps) |
| Walked into a wall | 168 (5.5% of steps) | 262 (10.7% of steps) |
| Asked for the valid-action list | 252 (8.2% of steps) | 28 (1.1% of steps) |
| Returned to a view seen in the last 6 steps (cycling) | 752 (24.6% of steps) | 667 (27.2% of steps) |
| Longest run of the same action, mean over tasks | 3.8 | 4.1 |

## What the harness did

| Mechanism | Count |
|---|---|
| Agent steps | 2448 |
| Rejected before execution — T: action not in the grammar | 924 |
| Rejected before execution — T: object not in the latest observation | 373 |
| Rejected before execution — L: precondition the environment enforces | 202 |
| … steps where the model then produced a valid action | 723 |
| … steps where it was still invalid after 2 retries | 210 |
| E: loop notes added to the prompt | 726 |
| T: "pick up" rewritten to the environment's "pickup" | 20 |
| Rejections that were actually valid actions (false positives) | 0 |

## By BabyAI level

| BabyAI level | Tasks | Baseline progress | Full progress | Change |
|---|---|---|---|---|
| GoToRedBall | 4 | 25.0 | 100.0 | +75.0 |
| PickupDistDebug | 4 | 12.5 | 75.0 | +62.5 |
| GoToRedBlueBall | 4 | 50.0 | 100.0 | +50.0 |
| OpenDoorLoc | 4 | 37.5 | 75.0 | +37.5 |
| PickupLoc | 4 | 12.5 | 50.0 | +37.5 |
| OpenDoorsOrderN4Debug | 4 | 37.5 | 68.8 | +31.2 |
| GoToRedBallGrey | 4 | 62.5 | 87.5 | +25.0 |
| GoToDoor | 4 | 37.5 | 62.5 | +25.0 |
| PickupAbove | 4 | 0.0 | 25.0 | +25.0 |
| Unlock | 4 | 12.5 | 37.5 | +25.0 |
| BlockedUnlockPickup | 4 | 0.0 | 25.0 | +25.0 |
| GoToSeqS5R2 | 4 | 0.0 | 22.9 | +22.9 |
| GoToObjS6 | 4 | 87.5 | 100.0 | +12.5 |
| GoToLocalS8N7 | 4 | 87.5 | 100.0 | +12.5 |
| OpenRedDoor | 4 | 50.0 | 62.5 | +12.5 |
| UnblockPickup | 4 | 25.0 | 37.5 | +12.5 |
| KeyCorridorS6R3 | 4 | 0.0 | 10.0 | +10.0 |
| Open | 4 | 12.5 | 20.8 | +8.3 |
| OpenRedBlueDoorsDebug | 4 | 50.0 | 56.2 | +6.2 |
| FindObjS7 | 4 | 0.0 | 5.0 | +5.0 |
| UnlockToUnlock | 4 | 16.7 | 20.8 | +4.2 |
| GoToRedBallNoDists | 4 | 75.0 | 75.0 | +0.0 |
| GoToObjMazeS7 | 4 | 41.7 | 41.7 | +0.0 |
| GoToImpUnlock | 4 | 12.5 | 12.5 | +0.0 |
| Pickup | 4 | 8.3 | 8.3 | +0.0 |
| UnlockLocalDist | 4 | 8.3 | 8.3 | +0.0 |
| UnlockPickupDist | 4 | 0.0 | 0.0 | +0.0 |
| GoToObjDoor | 4 | 87.5 | 75.0 | -12.5 |

## Tasks where the harness helped

- **Task 1** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 10. Baseline: 2 unrecognized actions, 20 cycling steps, longest same-action run 13. Harness: 0 unrecognized, 1 cycling; rejected 1× ungrounded_object, 5× malformed_action; 2 loop notes.
- **Task 2** (GoToRedBallGrey, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 8. Baseline: 9 unrecognized actions, 3 cycling steps, longest same-action run 4. Harness: 2 unrecognized, 2 cycling; rejected 2× ungrounded_object, 10× malformed_action; 2 loop notes.
- **Task 4** (GoToRedBall, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 25. Baseline: 8 unrecognized actions, 11 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 2 cycling; rejected 3× ungrounded_object, 1× malformed_action; 2 loop notes.
- **Task 5** (GoToRedBall, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 14. Baseline: 15 unrecognized actions, 3 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 8 cycling; rejected 3× ungrounded_object, 2× malformed_action; 8 loop notes.
- **Task 6** (GoToRedBall, easy; goal: *go to a red ball*): progress 0.00 → 1.00, steps 30 → 4. Baseline: 2 unrecognized actions, 13 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 0 cycling; rejected 1× ungrounded_object, 1× malformed_action.
- **Task 7** (GoToRedBall, easy; goal: *go to the red ball*): progress 0.00 → 1.00, steps 30 → 1. Baseline: 6 unrecognized actions, 11 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 10** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 0.50 → 1.00, steps 30 → 7. Baseline: 3 unrecognized actions, 20 cycling steps, longest same-action run 11. Harness: 0 unrecognized, 2 cycling; rejected 4× malformed_action; 2 loop notes.
- **Task 14** (GoToObjS6, easy; goal: *go to the yellow box*): progress 0.50 → 1.00, steps 30 → 2. Baseline: 8 unrecognized actions, 18 cycling steps, longest same-action run 8. Harness: 0 unrecognized, 0 cycling; no rejections or loop notes, so any change came from the always-on context (C) and state summary (S).
- **Task 16** (GoToLocalS8N7, easy; goal: *go to the yellow ball*): progress 0.50 → 1.00, steps 30 → 5. Baseline: 7 unrecognized actions, 7 cycling steps, longest same-action run 4. Harness: 0 unrecognized, 0 cycling; 1 loop notes.
- **Task 28** (GoToSeqS5R2, easy; goal: *go to the red door and go to a green door*): progress 0.00 → 0.67, steps 30 → 30. Baseline: 5 unrecognized actions, 20 cycling steps, longest same-action run 6. Harness: 0 unrecognized, 11 cycling; rejected 2× ungrounded_object; 11 loop notes.
- **Task 30** (GoToSeqS5R2, hard; goal: *go to the grey box and go to the purple box*): progress 0.00 → 0.25, steps 30 → 30. Baseline: 6 unrecognized actions, 5 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 16 cycling; rejected 5× malformed_action, 6× precondition, 1× ungrounded_object; 15 loop notes.
- **Task 32** (GoToRedBlueBall, easy; goal: *go to the blue ball*): progress 0.50 → 1.00, steps 30 → 3. Baseline: 2 unrecognized actions, 7 cycling steps, longest same-action run 3. Harness: 0 unrecognized, 0 cycling; rejected 1× ungrounded_object.

## Tasks where the harness hurt

- **Task 9** (GoToRedBallNoDists, easy; goal: *go to the red ball*): progress 1.00 → 0.50, steps 12 → 30. Baseline: 3 unrecognized actions, 1 cycling steps, longest same-action run 2. Harness: 0 unrecognized, 9 cycling; rejected 11× malformed_action, 1× ungrounded_object; 9 loop notes.
- **Task 43** (GoToObjDoor, easy; goal: *go to a blue door*): progress 1.00 → 0.00, steps 30 → 30. Baseline: 19 unrecognized actions, 0 cycling steps, longest same-action run 1. Harness: 1 unrecognized, 6 cycling; rejected 2× precondition, 2× ungrounded_object, 12× malformed_action; 6 loop notes.

## Caveats

- One run per configuration at temperature 0; no repetitions yet, so run-to-run variance is not measured.
- Models run 4-bit quantized through Ollama.
- Part of T's effect is correcting a benchmark inconsistency (the instruction says "pick up", the environment only accepts "pickup"); see the leave-one-out section for its separate measurement when available.
- AgentBoard's data has been public since 2024 and may be in the models' training data; this affects both arms alike.