#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/../.."
batch=${1:?Use a fresh batch directory}
pilot=models/runs/swpaca-era-prefix-seed42
scripts=research/swpaca-setlist-generation
mkdir "$batch"
export OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
options=(--split era-stratified --vocabulary training --no-features --device cpu --seed 42 --epochs 1500)
.venv/cpu/bin/python -m models.setlist_forecasting.train --architecture tiny --calendar year "${options[@]}" --run-dir "$batch/year" > "$batch/year.log"
.venv/cpu/bin/python -m models.setlist_forecasting.train --architecture medium --calendar era "${options[@]}" --run-dir "$batch/capacity" > "$batch/capacity.log"
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/cpu/bin/python "$scripts/fit_backoffs.py" "$batch" "$pilot" > "$batch/backoffs.log"
.venv/cpu/bin/python "$scripts/score_year_samples.py" "$batch" "$pilot"
PYTHONHASHSEED=42 MPLCONFIGDIR=/tmp/gd-discovery-mpl OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. .venv/eras/bin/python "$scripts/discover_eras.py" "$batch/discovery"
PYTHONHASHSEED=42 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=. .venv/eras/bin/python "$scripts/check_era_signal.py" "$batch/discovery"
.venv/cpu/bin/python "$scripts/summarize_five.py" "$batch" "$pilot"
.venv/cpu/bin/python "$scripts/evaluate_openings.py" "$batch/capacity"
