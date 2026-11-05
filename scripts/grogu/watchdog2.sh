#!/usr/bin/env bash
# Watchdog: no run may finish with its model partly on the CPU (slower, and different
# numbers from a full-GPU run). Every 20 s it lists the loaded models of every Ollama
# server; for a model shown with any CPU share it
#   1. kills every run.py / smoke.py process that uses that model on that server,
#   2. archives the partial output (night/crashed/) and puts the job back at the front of
#      queue2.txt (a smoke check is re-queued and its .failed mark removed),
#   3. unloads the model from that server, so the next load starts clean.
# It also unloads, on every server, any loaded model that no running process is using
# there, so idle models do not hold GPU memory that the next load needs.
set -u
N="$HOME/thesis/night"
export PATH="$HOME/.local/bin:$PATH"
log() { echo "$(date '+%F %T') [watchdog] $*" >> "$N/night.log"; }
front() { exec 8>"$N/queue.lock"; flock 8; { echo "$1"; cat "$N/queue2.txt"; } > "$N/q.wd" \
          && mv "$N/q.wd" "$N/queue2.txt"; flock -u 8; exec 8>&-; }
arg() { echo "$2" | awk -v k="$1" 'f{print; exit} $0==k{f=1}'; }
log "start"
while true; do
  for port in 11435 11436 11437; do
    OLLAMA_HOST=127.0.0.1:$port ollama ps 2>/dev/null | awk 'NR>1 && /CPU/ {print $1}' | while read -r model; do
      m="${model%:latest}"
      log "CPU offload on :$port for $model"
      for pid in $(pgrep -f -- "--model ($m|$model) "); do
        env_host=$(tr '\0' '\n' < /proc/$pid/environ 2>/dev/null | sed -n 's/^OLLAMA_HOST=//p')
        [ "${env_host:-127.0.0.1:11434}" = "127.0.0.1:$port" ] || continue
        cmd=$(tr '\0' '\n' < /proc/$pid/cmdline 2>/dev/null); cwd=$(readlink /proc/$pid/cwd)
        noq=$(tr '\0' '\n' < /proc/$pid/environ 2>/dev/null | grep -c '^SLM_NO_QUIRK=1')
        kill "$pid"; sleep 3
        if echo "$cmd" | grep -q "scripts/smoke.py"; then
          rm -f "$N/smoke/${m//:/_}.failed"; front "smoke|FINAL|$m||||"
          log "killed smoke $m (pid $pid), re-queued"
        else
          out=$(arg --out "$cmd"); cfg=$(arg --config "$cmd"); ids=$(arg --ids "$cmd")
          t=$(arg --temperature "$cmd"); s=$(arg --seed "$cmd")
          targs=""; [ -n "$t" ] && targs="--temperature $t --seed $s"
          if [ "$noq" -gt 0 ]; then
            out=$(arg --out "$cmd")
            [ -n "$out" ] && [ ! -f "$out/summary.json" ] && mv "$out" "$N/crashed/noquirk_$(basename "$(dirname "$out")")_$(basename "$out")_cpu" 2>/dev/null
            out=$(arg --out "$cmd"); cfg=$(arg --config "$cmd"); ids=$(arg --ids "$cmd")
            t=$(arg --temperature "$cmd"); s=$(arg --seed "$cmd"); targs=""; [ -n "$t" ] && targs="--temperature $t --seed $s"
            mv "$out.log" "$N/crashed/" 2>/dev/null
            front "runnq|$cwd|$m|$cfg|$ids|$targs|$out"
            log "killed no-quirk run $m (pid $pid), re-queued -> $out"
          elif [ -n "$out" ] && [ ! -f "$out/summary.json" ]; then
            mv "$out" "$N/crashed/$(basename "$(dirname "$out")")_$(basename "$out")_cpu_$(date +%H%M%S)" 2>/dev/null
            mv "$out.log" "$N/crashed/" 2>/dev/null
            front "run|$cwd|$m|$cfg|$ids|$targs|$out"
            log "killed run $m $cfg $targs (pid $pid), re-queued -> $out"
          fi
        fi
      done
      curl -s "http://127.0.0.1:$port/api/generate" -d "{\"model\":\"$model\",\"keep_alive\":0}" > /dev/null
      log "unloaded $model from :$port"
    done
  done

  for port in 11435 11436 11437; do
    OLLAMA_HOST=127.0.0.1:$port ollama ps 2>/dev/null | awk 'NR>1 {print $1}' | while read -r model; do
      m="${model%:latest}"; used=0
      for pid in $(pgrep -f -- "--model ($m|$model) "); do
        h=$(tr '\0' '\n' < /proc/$pid/environ 2>/dev/null | sed -n 's/^OLLAMA_HOST=//p')
        [ "${h:-127.0.0.1:11434}" = "127.0.0.1:$port" ] && used=1
      done
      if [ $used -eq 0 ]; then
        curl -s "http://127.0.0.1:$port/api/generate" -d "{\"model\":\"$model\",\"keep_alive\":0}" > /dev/null
        log "idle: unloaded $model from :$port"
      fi
    done
  done
  pgrep -f "night/worker.sh" > /dev/null || pgrep -f noquirk.sh > /dev/null || { log "no workers left, exit"; exit 0; }
  sleep 20
done
