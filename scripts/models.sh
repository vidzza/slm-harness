#!/usr/bin/env bash
# Baselines and harness runs for the other small models (RQ4, model side), on
# the 28-task development subset at AgentBoard's settings (temperature 0).
# Each model is smoke-checked first (baseline and full); a model whose smoke
# check fails is skipped. Usage: scripts/models.sh llama3.1:8b phi4-mini
set -u
MAIN="$(cd "$(dirname "$0")/.." && pwd)"
PY="$MAIN/.venv-ab/bin/python"
LOG="$MAIN/runs/babyai/models.log"
DEV28=$(python3 -c "print(','.join(str(i) for i in range(0,112,4)))")
mkdir -p "$(dirname "$LOG")"
say() { echo "$(date '+%F %T')  $*" | tee -a "$LOG"; }

cd "$MAIN"
for model in "$@"; do
  dir="$MAIN/runs/babyai/${model//:/_}"
  mkdir -p "$dir"
  say "smoke $model"
  if ! PYTHONPATH="$MAIN" $PY scripts/smoke.py --model "$model" --configs baseline full \
        > "$dir/smoke.log" 2>&1; then
    say "smoke $model FAILED — skipped (see $dir/smoke.log)"
    continue
  fi
  for config in baseline full; do
    say "start $model $config"
    PYTHONPATH="$MAIN" $PY scripts/run.py --env babyai --model "$model" --config $config \
        --ids "$DEV28" --out "$dir/dev28_$config" > "$dir/dev28_$config.log" 2>&1
    say "done $model $config (exit $?)"
  done
done
say "MODELS FINISHED"
