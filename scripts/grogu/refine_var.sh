#!/usr/bin/env bash
# Validation of the refined harness on the development model and tasks (grogu).
# Same protocol as scripts/variance.sh: Qwen2.5-7B, 28-task subset, temperature 0.7,
# seeds 1-3. Arms: baseline, v3 (main, cba774e) and v5 (refine: L drop + door rules).
# Every arm is smoke-checked first at the same temperature. Runs against the second
# Ollama server (port 11435) so the models queue on 11434 is not disturbed.
set -u
export PATH="$HOME/.local/bin:$PATH"
export OLLAMA_HOST=127.0.0.1:11435
MAIN="$HOME/thesis/slm-harness"
REF="$HOME/thesis/slm-harness-refine"
V3H="$HOME/thesis/slm-harness-v3h"     # main (cba774e) + provenance/OLLAMA_HOST, same agent
PY="$MAIN/.venv/bin/python"
OUT="$MAIN/runs/babyai/qwen2.5_7b/var_grogu"
LOG="$OUT/variance.log"
T=0.7
DEV28=$(python3 -c "print(','.join(str(i) for i in range(0,112,4)))")
mkdir -p "$OUT"
say() { echo "$(date '+%F %T')  $*" | tee -a "$LOG"; }

# name | code dir | config.  Baseline is AgentBoard's agent in both trees; it runs from REF
# because only REF's run.py reads OLLAMA_HOST.
ARMS=("baseline|$REF|baseline" "v3|$V3H|full" "v5|$REF|full")
say "smoke v5 (T=$T)"
if ! (cd "$REF" && PYTHONPATH="$REF" $PY scripts/smoke.py --model qwen2.5:7b --configs full \
      --temperature $T --seed 1 > "$OUT/smoke_v5.log" 2>&1); then
  say "smoke v5 FAILED — stopping (see $OUT/smoke_v5.log)"; exit 1
fi
say "smoke v5 OK"
for seed in 1 2 3; do
  for arm in "${ARMS[@]}"; do
    IFS='|' read -r name dir config <<< "$arm"
    say "start $name seed $seed"
    (cd "$dir" && PYTHONPATH="$dir" $PY scripts/run.py --env babyai --model qwen2.5:7b \
        --config $config --ids $DEV28 --temperature $T --seed $seed \
        --out "$OUT/${name}_s$seed" > "$OUT/${name}_s$seed.log" 2>&1)
    say "done $name seed $seed (exit $?)"
  done
done
say "REFINE VARIANCE FINISHED"
