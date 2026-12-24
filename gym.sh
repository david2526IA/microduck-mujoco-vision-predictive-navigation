#!/usr/bin/env bash
# Keep ROS overlays out of the locked interpreter and use one GL backend per process.
set -euo pipefail
cd "$(dirname "$0")"
unset PYTHONPATH
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MUJOCO_GL=glfw
for arg in "$@"; do
  if [[ "$arg" == --headless ]]; then export MUJOCO_GL=egl; fi
done
if [[ ! -x .venv/bin/python ]] || ! .venv/bin/python -c "import cv2" 2>/dev/null; then uv sync --frozen; fi
exec .venv/bin/python -m duckworld.live "$@"
