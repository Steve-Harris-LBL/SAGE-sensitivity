#!/bin/bash
# Run once on a Lawrencium LOGIN node. Builds the environment with the same package versions as the Asus interpreter (_env/dv,
# Python 3.13.13, numpy 2.5.1, pandas 3.0.3, scipy 1.18.0; pins from _env/dv-requirements.txt). Sensitivity 16, DELL-17, 2026-12-15.
# If "conda" is not found, load it the way the sodium study's shannon-validation environment was built (module load anaconda3 or similar).
set -euo pipefail
E="$HOME/.conda/envs/sage-oe"
if ! command -v conda >/dev/null 2>&1; then
  module load anaconda3 2>/dev/null || module load miniconda3 2>/dev/null || module load python 2>/dev/null || true
fi
command -v conda >/dev/null 2>&1 || { echo "conda not found; run 'module avail' and load the module that provides conda, then rerun"; exit 4; }
[ -x "$E/bin/python" ] || conda create -y -p "$E" -c conda-forge --override-channels "python=3.13"
"$E/bin/python" -m pip install --no-cache-dir "numpy==2.5.1" "pandas==3.0.3" "scipy==1.18.0" "python-dateutil==2.9.0.post0" "six==1.17.0" "tzdata==2026.3"
"$E/bin/python" -c "import sys,numpy,pandas,scipy;print('python',sys.version.split()[0],'numpy',numpy.__version__,'pandas',pandas.__version__,'scipy',scipy.__version__)" | tee lawrencium/ENV_LAWRENCIUM.txt
