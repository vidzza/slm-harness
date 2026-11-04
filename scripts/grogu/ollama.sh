#!/usr/bin/env bash
# Ollama server for the thesis runs on grogu (userspace, no sudo).
# One server sees both RTX 3090s; each model fits on one GPU, so two run.py
# processes with different models run in parallel, one model per GPU.
# OLLAMA_NUM_PARALLEL=1: each model answers one request at a time, as on the
# laptop, so batching cannot change temperature-0 outputs.
#   ~/thesis/ollama.sh start | stop | status | log
#   PORT=11435 ~/thesis/ollama.sh start     second server (run.py reads OLLAMA_HOST)
set -u
PORT="${PORT:-11434}"
BIN="$HOME/.local/bin/ollama"
SUF=$([ "$PORT" = 11434 ] && echo "" || echo "_$PORT")
LOG="$HOME/thesis/ollama$SUF.log"
PIDF="$HOME/thesis/ollama$SUF.pid"

export OLLAMA_HOST=127.0.0.1:$PORT
export OLLAMA_MODELS="$HOME/.ollama/models"
export OLLAMA_NUM_PARALLEL=1
export OLLAMA_MAX_LOADED_MODELS="${MAXMODELS:-2}"
export OLLAMA_KEEP_ALIVE="${KEEPALIVE:-30m}"

running() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; }

case "${1:-status}" in
  start)
    if running; then echo "already running (pid $(cat "$PIDF"))"; exit 0; fi
    setsid nohup "$BIN" serve >> "$LOG" 2>&1 < /dev/null &
    echo $! > "$PIDF"
    for _ in $(seq 1 30); do
      curl -fs "http://$OLLAMA_HOST/api/version" >/dev/null && break; sleep 1
    done
    echo "started pid $(cat "$PIDF"): $(curl -fs "http://$OLLAMA_HOST/api/version")"
    ;;
  stop)
    running && kill "$(cat "$PIDF")" && echo stopped || echo "not running"
    rm -f "$PIDF"
    ;;
  status)
    if running; then
      echo "running (pid $(cat "$PIDF")) $(curl -fs "http://$OLLAMA_HOST/api/version")"
      "$BIN" ps
    else
      echo "not running"
    fi
    nvidia-smi --query-gpu=index,memory.used,memory.total,utilization.gpu --format=csv,noheader
    ;;
  log) tail -n 40 "$LOG" ;;
  *) echo "usage: $0 start|stop|status|log"; exit 1 ;;
esac
