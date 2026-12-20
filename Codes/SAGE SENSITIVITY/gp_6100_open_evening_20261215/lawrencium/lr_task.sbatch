#!/bin/bash
# One open-evening fleet per array task. $1 is "check" or "main". Written by Sensitivity 16 on DELL-17, 2026-12-15.
#SBATCH --account=pc_sagebess
#SBATCH --partition=lr8
#SBATCH --qos=lr_normal
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=06:00:00
#SBATCH --output=lr_logs/%x_%A_%a.out
# Node exclusions copied from the sodium study's batches of 2026-12-15 (Funding/asus_s1_tables_v1/f4/F4_mesh96_20261215/launch.sbatch).
#SBATCH --exclude=n0002.lr8,n0014.lr8,n0028.lr8,n0063.lr8,n0027.lr8,n0000.lr8,n0001.lr8,n0011.lr8,n0016.lr8,n0018.lr8,n0023.lr8,n0032.lr8,n0035.lr8,n0038.lr8,n0040.lr8,n0041.lr8,n0045.lr8,n0047.lr8,n0048.lr8,n0049.lr8,n0051.lr8,n0052.lr8,n0055.lr8,n0058.lr8,n0061.lr8
set -euo pipefail
# Amended 2026-12-16 (DELL-17): the environment lives in scratch because the Lawrencium home folder is at its quota.
cd "$SLURM_SUBMIT_DIR/.."
m="$PWD/lr_mutable/${SLURM_ARRAY_JOB_ID}_${SLURM_ARRAY_TASK_ID}"
mkdir -p "$m"/{tmp,cache,config,matplotlib}
export TMPDIR="$m/tmp" XDG_CACHE_HOME="$m/cache" XDG_CONFIG_HOME="$m/config" MPLCONFIGDIR="$m/matplotlib"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 PYTHONIOENCODING=utf-8 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
"/global/scratch/users/${USER:?}/sage_oe_env_20261216/env/bin/python" -B lawrencium/lr_worker.py "$1" "$SLURM_ARRAY_TASK_ID"
