#!/bin/bash
# Run once on a Lawrencium LOGIN node, from the package folder. Builds the environment with the same package versions as the Asus interpreter (_env/dv,
# Python 3.13.13, numpy 2.5.1, pandas 3.0.3, scipy 1.18.0; pins from _env/dv-requirements.txt). Sensitivity 16, DELL-17, 2026-12-15.
# Amended 2026-12-16: the Lawrencium home folder is at its quota (a 1 MB write there fails), so the environment, the conda package cache
# and every cache conda or pip would put under $HOME now live in scratch. HOME is pointed at scratch for this script only.
set -euo pipefail
R="/global/scratch/users/${USER:?}/sage_oe_env_20261216"
E="$R/env"
if ! command -v conda >/dev/null 2>&1; then
  module load miniforge3/25.9.1 2>/dev/null || module load miniforge3 2>/dev/null || module load anaconda3 2>/dev/null || module load miniconda3 2>/dev/null || true
fi
command -v conda >/dev/null 2>&1 || { echo "conda not found; run 'module avail' and load the module that provides conda, then rerun"; exit 4; }
mkdir -p "$R/home" "$R/pkgs" "$R/cache"
export HOME="$R/home" CONDA_PKGS_DIRS="$R/pkgs" XDG_CACHE_HOME="$R/cache" PIP_CACHE_DIR="$R/cache/pip" CONDA_REGISTER_ENVS=false
[ -x "$E/bin/python" ] || conda create -y -p "$E" -c conda-forge --override-channels "python=3.13"
"$E/bin/python" -m pip install --no-cache-dir "numpy==2.5.1" "pandas==3.0.3" "scipy==1.18.0" "python-dateutil==2.9.0.post0" "six==1.17.0" "tzdata==2026.3"
"$E/bin/python" -c "import sys,numpy,pandas,scipy;print('python',sys.version.split()[0],'numpy',numpy.__version__,'pandas',pandas.__version__,'scipy',scipy.__version__,'env','$E')" | tee lawrencium/ENV_LAWRENCIUM.txt
