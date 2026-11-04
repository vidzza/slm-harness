#!/usr/bin/env bash
# Night queue worker. Pops one job at a time from queue.txt (under a lock) and runs it.
# Job line:  kind|code|model|config|ids|targs|out
#   kind=smoke  smoke.py (baseline and full, temperature 0) with code; writes smoke/<model>.ok|.failed
#   kind=run    run.py; if smoke/<model>.required exists, waits for its smoke result first
# code may be FINAL (resolved at run time to the chosen frozen harness). A job whose output
# already has summary.json is skipped, so the queue can be re-run safely.
# Exits when the queue is empty and CLOSED exists.
set -u
ID="$1"
N="$HOME/thesis/night"
export PATH="$HOME/.local/bin:$PATH"
export OLLAMA_HOST=127.0.0.1:11436
PY="$HOME/thesis/slm-harness/.venv/bin/python"
log() { echo "$(date '+%F %T') [w$ID] $*" >> "$N/night.log"; }

claim() {
  exec 9>"$N/queue.lock"
  flock 9
  local line
  line=$(head -n 1 "$N/queue.txt" 2>/dev/null)
  [ -n "$line" ] && sed -i '1d' "$N/queue.txt"
  flock -u 9
  echo "$line"
}

log "start"
while true; do
  job=$(claim)
  if [ -z "$job" ]; then
    [ -f "$N/CLOSED" ] && { log "queue closed, exit"; exit 0; }
    sleep 60; continue
  fi
  IFS='|' read -r kind code model config ids targs out <<< "$job"
  [ "$code" = FINAL ] && code=$(readlink -f "$HOME/thesis/slm-harness-final")
  tag="${model//:/_}"
  if [ "$kind" = smoke ]; then
    log "smoke $model ($(basename "$code"))"
    if (cd "$code" && PYTHONPATH="$code" $PY scripts/smoke.py --model "$model" \
          --configs baseline full > "$N/smoke/$tag.log" 2>&1); then
      touch "$N/smoke/$tag.ok"; log "smoke $model OK"
    else
      touch "$N/smoke/$tag.failed"; log "smoke $model FAILED"
    fi
    continue
  fi
  # Smoke gate. <tag>.required: every config waits; <tag>.required_full: only harness
  # configs wait (baselines of models that already passed a smoke check today).
  # A job whose smoke result is pending goes back to the end of the queue, so workers
  # never block each other.
  if [ -f "$N/smoke/$tag.required" ] || { [ -f "$N/smoke/$tag.required_full" ] && [ "$config" != baseline ]; }; then
    if [ -f "$N/smoke/$tag.failed" ]; then log "skip $model $config -> $out (smoke failed)"; continue; fi
    if [ ! -f "$N/smoke/$tag.ok" ]; then
      exec 9>"$N/queue.lock"; flock 9; echo "$job" >> "$N/queue.txt"; flock -u 9; exec 9>&-
      sleep 15; continue
    fi
  fi
  if [ -f "$out/summary.json" ]; then log "skip $out (exists)"; continue; fi
  mkdir -p "$(dirname "$out")"
  log "start $model $config $targs -> ${out#$HOME/thesis/slm-harness/runs/babyai/}"
  t0=$(date +%s)
  (cd "$code" && PYTHONPATH="$code" $PY scripts/run.py --env babyai --model "$model" \
      --config "$config" --ids "$ids" $targs --out "$out" > "$out.log" 2>&1)
  rc=$?
  log "done  $model $config $targs (exit $rc, $(( ($(date +%s) - t0) / 60 )) min)"
done
