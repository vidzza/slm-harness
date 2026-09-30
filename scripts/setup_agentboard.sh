#!/usr/bin/env bash
# Clone AgentBoard at the pinned commit, download its data (~1.4 GB), and
# create the Python 3.11 environment with this package installed.
set -euo pipefail

AGENTBOARD_COMMIT="bb7255e2daf1989069a186dad9e53f70680961db"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p third_party

if [ ! -d third_party/AgentBoard ]; then
  git clone https://github.com/hkust-nlp/AgentBoard.git third_party/AgentBoard
fi
git -C third_party/AgentBoard fetch --quiet --depth 1 origin "$AGENTBOARD_COMMIT" || true
git -C third_party/AgentBoard checkout --quiet "$AGENTBOARD_COMMIT"

if [ ! -d third_party/AgentBoard/data/babyai ]; then
  curl -L -o third_party/AgentBoard/data.tar.gz \
    https://huggingface.co/datasets/hkust-nlp/agentboard/resolve/main/data.tar.gz
  tar -xzf third_party/AgentBoard/data.tar.gz -C third_party/AgentBoard
  rm third_party/AgentBoard/data.tar.gz
fi

uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -e ".[dev]"
echo
echo "Done. Activate with:  source .venv/bin/activate"
