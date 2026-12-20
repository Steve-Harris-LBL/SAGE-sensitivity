#!/bin/bash
# Applies the pre-registered acceptance rule to the check set; on a fail it cancels the main array. Sensitivity 16, DELL-17, 2026-12-15.
#SBATCH --account=pc_sagebess
#SBATCH --partition=lr8
#SBATCH --qos=lr_normal
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:15:00
#SBATCH --job-name=sage_oe_accept
#SBATCH --output=lr_logs/%x_%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR/.."
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 TMPDIR="$PWD/lr_mutable/accept_tmp"
mkdir -p "$TMPDIR"
"$HOME/.conda/envs/sage-oe/bin/python" -B lawrencium/acceptance_lr.py --cancel-main
