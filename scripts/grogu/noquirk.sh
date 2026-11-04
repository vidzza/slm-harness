#!/usr/bin/env bash
# The frozen harness without the "pick up" -> "pickup" rewrite (SLM_NO_QUIRK=1), on the
# 28-task subset, seeds 1-3, for the four main models: measures how much of each model's
# gain comes from correcting the benchmark inconsistency. Waits for the v5/v3 decision.
set -u
N="$HOME/thesis/night"
F="$HOME/thesis/slm-harness/runs/babyai/final/dev28"
PY="$HOME/thesis/slm-harness/.venv/bin/python"
export PATH="$HOME/.local/bin:$PATH"
export OLLAMA_HOST=127.0.0.1:11435
export SLM_NO_QUIRK=1
DEV28=$(python3 -c "print(','.join(str(i) for i in range(0,112,4)))")
log() { echo "$(date '+%F %T') [noquirk] $*" >> "$N/night.log"; }
until [ -f "$N/decision.txt" ]; do sleep 60; done
code=$(readlink -f "$HOME/thesis/slm-harness-final")
log "start with $(basename "$code")"
for m in qwen2.5:7b llama3.1:8b phi4-mini mistral:7b-instruct-v0.2-q4_K_M; do
  for k in 1 2 3; do
    out="$F/${m//:/_}/noquirk_s$k"
    [ -f "$out/summary.json" ] && continue
    mkdir -p "$(dirname "$out")"
    log "start $m noquirk seed $k"
    (cd "$code" && PYTHONPATH="$code" $PY scripts/run.py --env babyai --model "$m" --config full \
        --ids "$DEV28" --temperature 0.7 --seed $k --out "$out" > "$out.log" 2>&1)
    log "done  $m noquirk seed $k (exit $?)"
  done
done
log "NOQUIRK FINISHED"
