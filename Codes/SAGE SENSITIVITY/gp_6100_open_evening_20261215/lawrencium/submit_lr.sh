#!/bin/bash
# Run on a Lawrencium login node from the package folder (the folder holding run_open_evening.py). Sensitivity 16, DELL-17, 2026-12-15.
# Submits: the check array (10 fleets), then the acceptance job after it, then the main array, which starts only if acceptance passes.
set -euo pipefail
# Amended 2026-12-16 (DELL-17): the environment lives in scratch because the Lawrencium home folder is at its quota.
PY="/global/scratch/users/${USER:?}/sage_oe_env_20261216/env/bin/python"
mkdir -p lawrencium/lr_logs
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
"$PY" -B run_open_evening.py --verify > lawrencium/VERIFY_LAWRENCIUM.json || { echo "REFUSING: run_open_evening.py --verify does not pass on Lawrencium (see lawrencium/VERIFY_LAWRENCIUM.json)"; exit 3; }
NC=$("$PY" -c "import json;print(len(json.load(open('lawrencium/LR_JOBS.json'))['check']))")
NM=$("$PY" -c "import json;print(len(json.load(open('lawrencium/LR_JOBS.json'))['main']))")
cd lawrencium
A=$(sbatch --parsable --job-name=sage_oe_check --array=0-$((NC-1)) lr_task.sbatch check)
B=$(sbatch --parsable --dependency=afterany:$A lr_accept.sbatch)
C=$(sbatch --parsable --job-name=sage_oe_main --dependency=afterok:$B --array=0-$((NM-1))%128 lr_task.sbatch main)
printf '{"submitted": "%s", "check_array": "%s", "acceptance": "%s", "main_array": "%s", "check_fleets": %s, "main_fleets": %s}\n' "$(date '+%Y-%m-%d %H:%M:%S %Z')" "$A" "$B" "$C" "$NC" "$NM" | tee SUBMITTED.json
