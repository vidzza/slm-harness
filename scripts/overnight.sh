#!/usr/bin/env bash
# Overnight queue (2026-09-30). Sequential so runs never compete for the GPU.
# Every new configuration is validated with smoke.py before its full batch;
# a batch is skipped if its smoke check fails.
set -u
cd "$(dirname "$0")/.."
PY=.venv-ab/bin/python
LOG=runs/overnight.log
DEV28=$(python3 -c "print(','.join(str(i) for i in range(0,112,4)))")
Q=qwen2.5:7b
QD=runs/babyai/qwen2.5_7b
say() { echo "$(date '+%F %T')  $*" | tee -a "$LOG"; }

# A. wait for the dev28 full_v2 run that is already going
while pgrep -f "dev28_full_v2" >/dev/null; do sleep 30; done
say "A done: qwen dev28 full_v2"

# B. main result: all 112 tasks, baseline and corrected harness
#    (both configurations passed smoke.py at 00:5x with this code)
for c in baseline full; do
  say "B start: qwen all112 $c"
  $PY scripts/run.py --env babyai --model $Q --config $c --ids all --out $QD/all112_$c > $QD/all112_$c.log 2>&1
  say "B done: qwen all112 $c (exit $?)"
done

# C. attribution: leave-one-out on the 28-task dev set, after smoke
say "C smoke: leave-one-out configs"
if $PY scripts/smoke.py --model $Q --configs minus_C minus_T minus_E minus_S minus_L > $QD/smoke_loo.log 2>&1; then
  for c in minus_C minus_T minus_E minus_S minus_L; do
    say "C start: qwen dev28 $c"
    $PY scripts/run.py --env babyai --model $Q --config $c --ids $DEV28 --out $QD/dev28_$c > $QD/dev28_$c.log 2>&1
    say "C done: qwen dev28 $c (exit $?)"
  done
else
  say "C SKIPPED: leave-one-out smoke failed (see $QD/smoke_loo.log)"
fi

# C2. how much comes from correcting the benchmark's pick up/pickup quirk alone
say "C2 smoke: full without the pickup rewrite"
if SLM_NO_QUIRK=1 $PY scripts/smoke.py --model $Q --configs full > $QD/smoke_noquirk.log 2>&1; then
  SLM_NO_QUIRK=1 $PY scripts/run.py --env babyai --model $Q --config full --ids $DEV28 --out $QD/dev28_full_noquirk > $QD/dev28_full_noquirk.log 2>&1
  say "C2 done: qwen dev28 full_noquirk (exit $?)"
else
  say "C2 SKIPPED: smoke failed (see $QD/smoke_noquirk.log)"
fi

# D. reproduction: does 8-bit quantization close the gap to the published Mistral numbers?
M=mistral:7b-instruct-v0.2-q8_0
MD=runs/babyai/mistral7b
say "D smoke: mistral q8 baseline"
if $PY scripts/smoke.py --model $M --configs baseline --prompt-format agentboard > $MD/smoke_q8.log 2>&1; then
  $PY scripts/run.py --env babyai --model $M --config baseline --prompt-format agentboard --ids $DEV28 --out $MD/dev28_baseline_abprompt_q8 > $MD/dev28_q8.log 2>&1
  say "D done: mistral q8 dev28 (exit $?)"
else
  say "D SKIPPED: smoke failed (see $MD/smoke_q8.log)"
fi
say "QUEUE FINISHED"
