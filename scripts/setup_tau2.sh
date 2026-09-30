#!/usr/bin/env bash
# Create the Python 3.12 environment and install tau2-bench from source at the
# exact commit the pilot runs used, then install this package in editable mode.
#
# tau2-bench requires Python >=3.12,<3.14 and locates its task data relative to
# its source tree, so it is cloned into third_party/ rather than installed from
# a wheel.
set -euo pipefail

TAU2_COMMIT="a2c024725189473d2d7cea3a5cfdbcc67478e41f"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ ! -d third_party/tau2-bench ]; then
  git clone https://github.com/sierra-research/tau2-bench.git third_party/tau2-bench
fi
git -C third_party/tau2-bench checkout --quiet "$TAU2_COMMIT"

uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e third_party/tau2-bench
uv pip install --python .venv/bin/python -e ".[dev]"

echo
echo "Done. Activate with:  source .venv/bin/activate"
