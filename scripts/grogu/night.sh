#!/usr/bin/env bash
# Night orchestrator, 2026-11-04 (grogu). Everything runs against the Ollama server on
# port 11436 through 4 queue workers (worker.sh). Order of priority:
#   P0  baselines that do not depend on the harness version (AgentBoard's agent):
#       4 core models on all 112 tasks at T=0; Llama/Phi/Mistral on the 28-task subset, seeds 1-3
#   --  wait for the v5-vs-v3 validation (Qwen, 3 seeds), decide by decide.py, freeze
#   P1  harness runs of the 4 core models with the frozen harness (112 tasks T=0; 28 tasks seeds)
#   P2  6 newer small models, smoke-gated: 28 tasks, T=0, baseline and harness
#   P3  leave-one-out ablation on Qwen2.5-7B with seeds (28 tasks, T=0.7, seeds 1-3)
#   P4  the 6 newer models with seeds (28 tasks, T=0.7, seeds 1-3)
# Outputs: ~/thesis/slm-harness/runs/babyai/final/{all112,dev28,ablation}/<model>/
# Reports: ~/thesis/night/REPORT_*.md when the queue is empty.
set -u
N="$HOME/thesis/night"
H="$HOME/thesis"
MAIN="$H/slm-harness"
R="$MAIN/runs/babyai"
F="$R/final"
V5="$H/slm-harness-final-v5"
PY="$MAIN/.venv/bin/python"
export PATH="$HOME/.local/bin:$PATH"
DEV28=$(python3 -c "print(','.join(str(i) for i in range(0,112,4)))")
ALL=0-111
CORE="qwen2.5:7b llama3.1:8b phi4-mini mistral:7b-instruct-v0.2-q4_K_M"
OTHER3="llama3.1:8b phi4-mini mistral:7b-instruct-v0.2-q4_K_M"
NEW="qwen3:8b qwen3.5:9b gemma3:4b gemma4:e4b granite3.3:8b olmo2:7b"
SEEDS="--temperature 0.7 --seed"
mkdir -p "$N/smoke" "$F"
touch "$N/queue.txt"
say() { echo "$(date '+%F %T') [night] $*" | tee -a "$N/night.log"; }
t() { echo "${1//:/_}"; }
enq() {        # append jobs
  exec 8>"$N/queue.lock"; flock 8; printf '%s\n' "$@" >> "$N/queue.txt"; flock -u 8; exec 8>&-
}
enq_front() {  # prepend jobs (smoke checks)
  exec 8>"$N/queue.lock"; flock 8
  { printf '%s\n' "$@"; cat "$N/queue.txt"; } > "$N/queue.tmp" && mv "$N/queue.tmp" "$N/queue.txt"
  flock -u 8; exec 8>&-
}
audit() {      # where every loaded model sits (GPU vs CPU), for the record
  for p in 11434 11435 11436; do
    OLLAMA_HOST=127.0.0.1:$p ollama ps 2>/dev/null | tail -n +2 | sed "s/^/$(date '+%T') :$p  /"
  done >> "$N/audit.log"
  nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader >> "$N/audit.log"
}

say "start (pid $$)"

# ---------------- P0: harness-independent baselines
enq "run|$V5|qwen2.5:7b|baseline|$ALL||$F/all112/qwen2.5_7b/baseline_t0" \
    "run|$V5|llama3.1:8b|baseline|$DEV28|$SEEDS 1|$F/dev28/llama3.1_8b/baseline_s1" \
    "run|$V5|llama3.1:8b|baseline|$ALL||$F/all112/llama3.1_8b/baseline_t0" \
    "run|$V5|phi4-mini|baseline|$DEV28|$SEEDS 1|$F/dev28/phi4-mini/baseline_s1" \
    "run|$V5|phi4-mini|baseline|$ALL||$F/all112/phi4-mini/baseline_t0" \
    "run|$V5|mistral:7b-instruct-v0.2-q4_K_M|baseline|$DEV28|$SEEDS 1|$F/dev28/mistral_7b-instruct-v0.2-q4_K_M/baseline_s1" \
    "run|$V5|mistral:7b-instruct-v0.2-q4_K_M|baseline|$ALL||$F/all112/mistral_7b-instruct-v0.2-q4_K_M/baseline_t0"
for k in 2 3; do for m in $OTHER3; do
  enq "run|$V5|$m|baseline|$DEV28|$SEEDS $k|$F/dev28/$(t $m)/baseline_s$k"
done; done
for w in 1 2 3 4; do
  if ! pgrep -f "night/worker.sh $w" > /dev/null; then
    setsid nohup "$N/worker.sh" $w >> "$N/worker_$w.out" 2>&1 < /dev/null &
  fi
done
say "P0 queued ($(wc -l < "$N/queue.txt") jobs), 4 workers on :11436"

# ---------------- decision v5 vs v3
VL="$R/qwen2.5_7b/var_grogu/variance.log"
waited=0
until grep -q -E "REFINE VARIANCE FINISHED|stopping" "$VL" 2>/dev/null || [ $waited -ge 14400 ]; do
  sleep 120; waited=$((waited + 120)); [ $((waited % 1800)) -eq 0 ] && audit
done
read -r choice m lo hi n3 n5 <<< "$($PY "$N/decide.py" "$R/qwen2.5_7b/var_grogu" "$V5")"
echo "$choice $m $lo $hi $n3 $n5" > "$N/decision.txt"
ln -sfn "$H/slm-harness-final-$choice" "$H/slm-harness-final"
say "DECISION: $choice  (v5 - v3 progress $m [$lo, $hi]; seeds v3=$n3 v5=$n5) -> $(readlink "$H/slm-harness-final")"

# Qwen2.5-7B on the 28-task subset with seeds = the validation runs (same machine, same server
# version, harness identical to the frozen one for a model without a thinking capability).
q="$F/dev28/qwen2.5_7b"; mkdir -p "$q"
for k in 1 2 3; do
  for pair in "baseline:baseline" "full:$choice"; do
    dst=${pair%%:*}; src=${pair##*:}
    if [ -f "$R/qwen2.5_7b/var_grogu/${src}_s$k/summary.json" ]; then
      ln -sfn "$R/qwen2.5_7b/var_grogu/${src}_s$k" "$q/${dst}_s$k"
    else
      cfg=$([ "$dst" = baseline ] && echo baseline || echo full)
      enq "run|FINAL|qwen2.5:7b|$cfg|$DEV28|$SEEDS $k|$q/${dst}_s$k"
    fi
  done
done

# ---------------- P1: harness runs of the core models with the frozen harness
smokes=(); for m in $CORE; do smokes+=("smoke|FINAL|$m||||"); done
enq_front "${smokes[@]}"
for m in $CORE; do touch "$N/smoke/$(t $m).required_full"; done
for m in $CORE; do
  enq "run|FINAL|$m|full|$ALL||$F/all112/$(t $m)/full_t0"
done
for k in 1 2 3; do for m in $OTHER3; do
  enq "run|FINAL|$m|full|$DEV28|$SEEDS $k|$F/dev28/$(t $m)/full_s$k"
done; done
say "P1 queued"

# ---------------- P2: newer models (wait for downloads)
until grep -q "PULLS FINISHED" "$H/pull_new.log" 2>/dev/null; do sleep 60; done
present=$(OLLAMA_HOST=127.0.0.1:11436 ollama list | awk 'NR>1{print $1}')
NEWOK=""
for m in $NEW; do
  if echo "$present" | grep -q -x -e "$m" -e "$m:latest"; then NEWOK="$NEWOK $m"; else say "not available: $m"; fi
done
smokes=(); for m in $NEWOK; do smokes+=("smoke|FINAL|$m||||"); done
[ -n "$NEWOK" ] && enq "${smokes[@]}"
for m in $NEWOK; do
  touch "$N/smoke/$(t $m).required"
  enq "run|FINAL|$m|baseline|$DEV28||$F/dev28/$(t $m)/baseline_t0" \
      "run|FINAL|$m|full|$DEV28||$F/dev28/$(t $m)/full_t0"
done
say "P2 queued:$NEWOK"

# ---------------- P3: leave-one-out ablation with seeds (Qwen2.5-7B)
a="$F/ablation/qwen2.5_7b"; mkdir -p "$a"
for k in 1 2 3; do
  for c in baseline full; do [ -e "$q/${c}_s$k" ] && ln -sfn "$(readlink -f "$q/${c}_s$k")" "$a/${c}_s$k"; done
  for c in minus_T minus_L minus_C minus_S minus_E; do
    enq "run|FINAL|qwen2.5:7b|$c|$DEV28|$SEEDS $k|$a/${c}_s$k"
  done
done
say "P3 queued"

# ---------------- P4: newer models with seeds
for k in 1 2 3; do for m in $NEWOK; do
  enq "run|FINAL|$m|baseline|$DEV28|$SEEDS $k|$F/dev28/$(t $m)/baseline_s$k" \
      "run|FINAL|$m|full|$DEV28|$SEEDS $k|$F/dev28/$(t $m)/full_s$k"
done; done
say "P4 queued; queue length $(wc -l < "$N/queue.txt")"
touch "$N/CLOSED"

# ---------------- wait for the workers, then report
while pgrep -f "night/worker.sh" > /dev/null; do sleep 300; audit; done
cd "$(readlink -f "$H/slm-harness-final")"
for s in all112 dev28; do $PY scripts/final_report.py "$F/$s" > "$N/REPORT_$s.md" 2>&1; done
$PY scripts/variance_report.py "$a" baseline full minus_T minus_L minus_C minus_S minus_E \
    > "$N/REPORT_ablation.md" 2>&1
say "NIGHT FINISHED"
