#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../.."
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
run_dir=${1:-models/runs/swpaca-era-prefix-seed42}
.venv/cpu/bin/python -m models.setlist_forecasting.train --architecture tiny --split era-stratified --vocabulary training --no-features --device cpu --seed 42 --epochs 1000 --run-dir "$run_dir"
.venv/cpu/bin/python research/swpaca-setlist-generation/evaluate_openings.py "$run_dir"
