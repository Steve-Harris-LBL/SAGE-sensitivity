"""Continuation gain on DELL-17, the machine where October's part C ran. Written by Sensitivity 16 on DELL-17, 2026-12-17.

Why this exists. continuation_gain_evolving.py (sha 90e78895...) ran its control on STEVE_ASUS at 08:46-08:50 on 2026-12-17. Evolving rmst
reproduced October (1.3e-12 relative); evolving logRPSY started from the same log-likelihood (1.7e-15) but followed a different L-BFGS-B
path, hit the 250-iteration limit where October converged at 212, and ended 4.2e-5 relative away in log-likelihood (gain 293.774 against
293.832). The 1e-6 rule was not loosened. October ran on DELL-17 with 4 BLAS threads, so this file repeats the control and the run THERE.

What it does. Imports continuation_gain_evolving.py unchanged (sha checked) and changes only three things:
  - the machine the wrapper allows to run the optimizer: DELL-17 instead of STEVE_ASUS;
  - every output goes under analysis/continuation_gain/dell17/, so the Asus's failed CONTINUATION_CONTROL.json stays untouched;
  - --run requires a passed control written by DELL-17 (same thread count, same October script), as the base script requires of the Asus.
Everything else (the 1e-6 rule, thread setting before numpy loads, row checks, hashes) is the base script's own code.

From Codes, on DELL-17:
  _env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving_dell17_20261217.py" --control --dry
  _env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving_dell17_20261217.py" --control
  _env/gpcam_env/Scripts/python.exe -u "SAGE sensitivity/gp_6100_open_evening_20261215/analysis/continuation_gain_evolving_dell17_20261217.py" --run
Expected time on DELL-17 (October's own records): control about 4 to 5 minutes, run at most about 8.
"""
import hashlib
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "continuation_gain_evolving.py"
BASE_SHA = "90e78895b45e834d0cd468e54771c77dd0f038ac5727d5052b1c12651f41ae41"
MACHINE = "DELL-17"

if hashlib.sha256(BASE.read_bytes()).hexdigest() != BASE_SHA:
    raise SystemExit(f"REFUSING: {BASE.name} is not the reviewed version")

# The base module sets the four BLAS thread variables from sys.argv at import, before it imports numpy.
spec = importlib.util.spec_from_file_location("cge_base", BASE)
cge = importlib.util.module_from_spec(spec)
sys.modules["cge_base"] = cge
spec.loader.exec_module(cge)

cge.ASUS = MACHINE                                   # the name the base script checks against platform.node().upper()
cge.OUT = cge.A / "continuation_gain" / "dell17"
cge.OUT_RUN = cge.OUT / "run"
cge.CONTROL_JSON = cge.OUT / "CONTINUATION_CONTROL.json"

if __name__ == "__main__":
    sys.exit(cge.main())
