#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../.."
# This is the original invocation. Pass a new directory to keep the original run.
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 .venv/cpu/bin/python -m models.setlist_forecasting.train \
  --architecture tiny --split temporal --vocabulary training --no-features --device cpu \
  --seed 42 --epochs 1000 --run-dir "${1:-models/runs/swpaca-tiny-cpu-20261118}"
