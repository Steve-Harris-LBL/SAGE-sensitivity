# -*- coding: utf-8 -*-
"""Proving run for the fitting launchers (ticket 86): the exact worker-pool return path the campaigns use.

Fits one small model per module (stage1_static_fits.task_fit and gpfit_common.task_fit) INSIDE a ProcessPoolExecutor worker
with kind="final", returns it pickled, unpickles it in the parent and predicts with it. This is the path that killed the
15:12 static launch at 15:46 (a nested noise function could not be pickled back) and that the earlier proving run had
bypassed by calling the fit directly. Exit code 0 only if both round trips succeed. Must be a file, not a stdin script:
spawned workers re-import the main module from its path.

Run from Codes:
  _env\\gpcam_env\\Scripts\\python.exe "SAGE sensitivity\\gp_replacement_20260923\\pool_proving_run.py"
"""
from __future__ import annotations

import importlib.util
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main() -> int:
    import numpy as np
    import pandas as pd
    spec = importlib.util.spec_from_file_location("stage1_static_fits", HERE / "stage1_static_fits.py")
    s1 = importlib.util.module_from_spec(spec); sys.modules["stage1_static_fits"] = s1; spec.loader.exec_module(s1)
    import gpfit_common as gc
    tr = pd.read_csv(HERE / "predictions" / "static_train_rows.csv"); te = pd.read_csv(HERE / "predictions" / "static_test_rows.csv")
    X = tr[s1.UCOLS].to_numpy(float)[:60]; XT = te[s1.UCOLS].to_numpy(float)
    t = time.time()
    with ProcessPoolExecutor(max_workers=2) as ex:
        f1 = ex.submit(s1.task_fit, ("logR", "final", X, np.log(tr["R"].to_numpy(float)[:60]), XT, np.log(te["R"].to_numpy(float)), 2, 1, "pool_proving_s1"))
        f2 = ex.submit(gc.task_fit, (False, "final", X, tr["L_mean"].to_numpy(float)[:60], XT, te["L_mean"].to_numpy(float), 2, 1, "pool_proving_gc", 0.15))
        r1, r2 = f1.result(), f2.result()
    ok = True
    for r, name in ((r1, "stage1_static_fits"), (r2, "gpfit_common")):
        g = pickle.loads(r.pop("_pickle")); m = np.asarray(g.posterior_mean(XT)["m(x)"], float)
        fine = bool(np.isfinite(m).all()) and r["held"] is not None
        ok &= fine
        print(f"{name}: pool round trip {'ok' if fine else 'FAILED'}; kept attempt {r['kept_attempt']} success {r['kept_success']} status {r['kept_status']} "
              f"nit {r['kept_nit']} nfev {r['attempts'][r['kept_attempt']]['nfev']} tol {r['attempts'][0].get('tol')} msg '{r['kept_message'][:45]}'; held rmse/sd {r['held']['rmse_over_sd']:.3f}", flush=True)
    print(f"{'PASSED' if ok else 'FAILED'} in {time.time() - t:.1f}s", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
