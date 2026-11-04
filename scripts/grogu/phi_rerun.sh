#!/usr/bin/env bash
# Rerun of the Phi-4-mini 112-task baseline: the first attempt started at 03:53, before the
# parser fix (050b927) was deployed, and crashed at 07:53 on the same AgentBoard parser bug.
export PATH=$HOME/.local/bin:$PATH
export OLLAMA_HOST=127.0.0.1:11435
C=$(readlink -f $HOME/thesis/slm-harness-final)
echo "$(date "+%F %T") [phi-rerun] start phi4-mini baseline all112 ($(basename $C))" >> /home/users/arodriguez326/thesis/night/night.log
cd $C && PYTHONPATH=$C /home/users/arodriguez326/thesis/slm-harness/.venv/bin/python scripts/run.py --env babyai --model phi4-mini --config baseline --ids 0-111 --out /home/users/arodriguez326/thesis/slm-harness/runs/babyai/final/all112/phi4-mini/baseline_t0 > /home/users/arodriguez326/thesis/slm-harness/runs/babyai/final/all112/phi4-mini/baseline_t0.log 2>&1
echo "$(date "+%F %T") [phi-rerun] done  phi4-mini baseline all112 (exit $?)" >> /home/users/arodriguez326/thesis/night/night.log
