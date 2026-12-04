#!/usr/bin/env bash
# 5-fold development CV (decision #29) with the settings chosen on fold 0 (results/ham10000/fold0_selection.md).
# Runs sequentially at low CPU priority; refuses to start on uncommitted code so every record points to a real commit.
# Fold 0 of small_cnn and resnet18_frozen is reused from the fold-0 grid (same settings, same package code);
# resnet18 fold 0 is rerun because the grid capped it at 12 epochs and the CV uses 15.
# A failed run is logged and the loop continues. The 2026-12-02/03 CV was run with this sequence; after an
# orderly reboot it was resumed from the lost run (resnet18_frozen fold 4), see results/ham10000/cv_summary.md.
# Usage (from machine-learning/dermatology):  nohup scripts/run_cv.sh > runs/cv.log 2>&1 &
# Then:                                       PYTHONPATH=src python -m derm_ml.cv_summary
set -uo pipefail
cd "$(dirname "$0")/.."
if [ -n "$(git status --porcelain --untracked-files=no)" ] || [ -n "$(git status --porcelain --untracked-files=all -- src scripts)" ]; then
  echo "Refusing to run: uncommitted changes. Commit first." >&2
  exit 1
fi
mkdir -p runs
PY=".venv/bin/python"
export PYTHONPATH=src
echo "=== $(date -u +%FT%TZ) start 5-fold CV on $(git rev-parse --short HEAD)"
run() { # model lr epochs patience folds...
  local m=$1 lr=$2 ep=$3 pa=$4; shift 4
  for f in "$@"; do
    echo "=== $(date -u +%FT%TZ) start CV $m lr=$lr fold=$f"
    nice -n 10 "$PY" -m derm_ml.train --model "$m" --fold "$f" --lr "$lr" --epochs "$ep" --patience "$pa" \
      || echo "=== $(date -u +%FT%TZ) FAILED $m fold=$f (exit $?)"
  done
}
run resnet18_frozen 3e-3 10 3 1 2 3 4
run resnet18        3e-4 15 3 0 1 2 3 4
run small_cnn       3e-4 20 4 1 2 3 4
echo "=== $(date -u +%FT%TZ) all CV runs done"
