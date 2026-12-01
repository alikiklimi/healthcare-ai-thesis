#!/usr/bin/env bash
# Fold-0 settings selection (decision #29). Runs sequentially at low CPU priority.
# Refuses to start on uncommitted code so every run record points to a real commit.
# Usage (from machine-learning/dermatology):  nohup scripts/run_fold0_selection.sh > runs/fold0_selection.log 2>&1 &
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -n "$(git status --porcelain --untracked-files=no)" ] || [ -n "$(git status --porcelain --untracked-files=all -- src scripts)" ]; then
  echo "Refusing to run: uncommitted changes. Commit first." >&2
  exit 1
fi
mkdir -p runs
PY=".venv/bin/python"
export PYTHONPATH=src
# model           lr      max epochs  patience
GRID=(
  "resnet18_frozen 1e-3   10          3"
  "resnet18_frozen 3e-3   10          3"
  "resnet18        1e-4   12          3"
  "resnet18        3e-4   12          3"
  "small_cnn       1e-3   20          4"
  "small_cnn       3e-4   20          4"
)
for row in "${GRID[@]}"; do
  read -r model lr epochs patience <<< "$row"
  echo "=== $(date -u +%FT%TZ) start $model lr=$lr"
  nice -n 10 "$PY" -m derm_ml.train --model "$model" --fold 0 --lr "$lr" --epochs "$epochs" --patience "$patience"
done
echo "=== $(date -u +%FT%TZ) all fold-0 runs done"
