#!/usr/bin/env bash
# Run-to-run variance: at temperature 0 Ollama is fully deterministic (a rerun
# of the 28-task baseline reproduced all 28 tasks exactly), so variance is
# measured by sampling: temperature 0.7, seeds 1-3, for baseline, v2 (main) and
# v3 (dev-v3 worktree) on the 28-task development subset. Each configuration is
# smoke-checked at the same temperature first; a failing configuration is skipped.
set -u
MAIN="$(cd "$(dirname "$0")/.." && pwd)"
DEV="$MAIN/../slm-harness-dev"
PY="$MAIN/.venv-ab/bin/python"
OUT="$MAIN/runs/babyai/qwen2.5_7b/var"
LOG="$OUT/variance.log"
T=0.7
DEV28=$(python3 -c "print(','.join(str(i) for i in range(0,112,4)))")
mkdir -p "$OUT"
say() { echo "$(date '+%F %T')  $*" | tee -a "$LOG"; }

# name | code dir | config
ARMS=("baseline|$MAIN|baseline" "v2|$MAIN|full" "v3|$DEV|full")
OK=()
for arm in "${ARMS[@]}"; do
  IFS='|' read -r name dir config <<< "$arm"
  say "smoke $name (T=$T)"
  if (cd "$dir" && PYTHONPATH="$dir" $PY scripts/smoke.py --model qwen2.5:7b --configs $config \
        --temperature $T --seed 1 > "$OUT/smoke_$name.log" 2>&1); then
    OK+=("$arm"); say "smoke $name OK"
  else
    say "smoke $name FAILED — skipped (see $OUT/smoke_$name.log)"
  fi
done

for seed in 1 2 3; do
  for arm in "${OK[@]}"; do
    IFS='|' read -r name dir config <<< "$arm"
    say "start $name seed $seed"
    (cd "$dir" && PYTHONPATH="$dir" $PY scripts/run.py --env babyai --model qwen2.5:7b \
        --config $config --ids $DEV28 --temperature $T --seed $seed \
        --out "$OUT/${name}_s$seed" > "$OUT/${name}_s$seed.log" 2>&1)
    say "done $name seed $seed (exit $?)"
  done
done
say "VARIANCE FINISHED"
