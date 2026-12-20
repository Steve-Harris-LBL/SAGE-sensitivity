# One-shot ADDITIVE patch of gpfit_common.py for FROM-DELL17-727 (Steve's ruling, ticket 93): a module-level noise class carrying each
# training row's measured sampling variance plus one learned constant, and optional per-row noise arguments on make_model, fit_one,
# score and task_fit. Every existing call keeps its behaviour (the new arguments default to None). Kept beside the library as the
# record of the edit.
from pathlib import Path

p = Path(__file__).resolve().parent / "gpfit_common.py"
s = p.read_text(encoding="utf-8")

# 1. the noise class, module-level so a fitted model pickles by reference
old = 'def make_model(is_log: bool, X: np.ndarray, y: np.ndarray, init: np.ndarray):\n'
new = '''class RowNoisePlusConstant:
    """Noise variance of training row i = v_i (measured sampling variance, fixed) + hps[index] (one learned constant). Treatment one of
    FROM-DELL17-726, ruled by Steve 2026-09-27 (FROM-DELL17-727, ticket 93). Positional: it answers only the training inputs it was
    built with, and refuses any other input, which the DELL-17 proof of 2026-09-27 measured gpCAM never asks for (FROM-DELL17-728).
    Module-level, so a fitted model pickles by reference from a worker process."""

    def __init__(self, index: int, X, v) -> None:
        self.index = int(index); self.X = np.asarray(X, float).copy(); self.v = np.asarray(v, float).copy()
        if len(self.v) != len(self.X):
            raise ValueError(f"RowNoisePlusConstant: {len(self.v)} noise variances for {len(self.X)} training rows")

    def __call__(self, x, hps):
        x = np.asarray(x, float)
        if len(x) == len(self.v) and np.array_equal(x, self.X):
            return self.v + float(hps[self.index])
        raise RuntimeError(f"RowNoisePlusConstant called on {len(x)} inputs that are not the training rows; the treatment carries no noise off the training set")


def make_model(is_log: bool, X: np.ndarray, y: np.ndarray, init: np.ndarray, noise_v=None):
'''
assert s.count(old) == 1; s = s.replace(old, new)

old = '    return cls(x_data=X, y_data=(np.exp(y) if is_log else y), init_hyperparameters=init, noise_function=HomoscedasticNoise(D + 1))\n'
new = ('    nf = RowNoisePlusConstant(D + 1, X, noise_v) if noise_v is not None else HomoscedasticNoise(D + 1)\n'
       '    return cls(x_data=X, y_data=(np.exp(y) if is_log else y), init_hyperparameters=init, noise_function=nf)\n')
assert s.count(old) == 1; s = s.replace(old, new)

# 2. fit_one carries the per-row noise into the model and records the noise model
old = 'def fit_one(is_log: bool, X: np.ndarray, y: np.ndarray, n_starts: int, seed: int, label: str, noise_floor: float = 1e-6) -> dict:\n'
new = 'def fit_one(is_log: bool, X: np.ndarray, y: np.ndarray, n_starts: int, seed: int, label: str, noise_floor: float = 1e-6, noise_v=None) -> dict:\n'
assert s.count(old) == 1; s = s.replace(old, new)
old = '    g = make_model(is_log, X, y, starts(D, rng, 1)[0])\n'
new = '    g = make_model(is_log, X, y, starts(D, rng, 1)[0], noise_v)\n'
assert s.count(old) == 1; s = s.replace(old, new)
old = '''            "kept_nit": best["nit"], "kept_at_bound": best["at_bound"], "attempts": attempts, "model": g}
'''
new = '''            "kept_nit": best["nit"], "kept_at_bound": best["at_bound"], "attempts": attempts, "model": g,
            "noise_model": "measured per-row variance plus one learned constant" if noise_v is not None else "one learned constant",
            "per_row_noise_variance_rms": (float(np.sqrt(np.mean(np.asarray(noise_v, float) ** 2))) if noise_v is not None else None)}
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 3. score: the predictive interval of a held-out row adds that row's own measured variance when given
old = 'def score(is_log: bool, g, X: np.ndarray, y: np.ndarray, criterion: float) -> dict:\n'
new = 'def score(is_log: bool, g, X: np.ndarray, y: np.ndarray, criterion: float, v_held=None) -> dict:\n'
assert s.count(old) == 1; s = s.replace(old, new)
old = '    s_pred = np.sqrt(s ** 2 + noise_var)\n'
new = '    vh = np.zeros(len(y)) if v_held is None else np.asarray(v_held, float)\n    s_pred = np.sqrt(s ** 2 + noise_var + vh)\n'
assert s.count(old) == 1; s = s.replace(old, new)
old = '''           "sd_z_predictive": float(np.std(z_pred, ddof=1)),
'''
new = '''           "sd_z_predictive": float(np.std(z_pred, ddof=1)), "measured_noise_var_rms_held": (None if v_held is None else float(np.sqrt(np.mean(vh ** 2)))),
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 4. task_fit: args[11] = training rows' measured variances (or None), args[12] = held rows' (or None)
old = '''    is_log, kind, X, y, Xh, yh, n_starts, seed, label, criterion = args[:10]
    noise_floor = float(args[10]) if len(args) > 10 else 1e-6
    t0 = time.time()
    r = fit_one(is_log, X, y, n_starts, seed, label, noise_floor)
    g = r.pop("model")
    r["held"] = score(is_log, g, Xh, yh, criterion) if Xh is not None else None
'''
new = '''    is_log, kind, X, y, Xh, yh, n_starts, seed, label, criterion = args[:10]
    noise_floor = float(args[10]) if len(args) > 10 and args[10] is not None else 1e-6
    noise_v = args[11] if len(args) > 11 else None
    v_held = args[12] if len(args) > 12 else None
    t0 = time.time()
    r = fit_one(is_log, X, y, n_starts, seed, label, noise_floor, noise_v)
    g = r.pop("model")
    r["held"] = score(is_log, g, Xh, yh, criterion, v_held) if Xh is not None else None
'''
assert s.count(old) == 1; s = s.replace(old, new)
old = '''        r["held_pred"] = {"m": m.tolist(), "s": sd.tolist(), "y": np.asarray(yh, float).tolist(), "noise_var": float(np.asarray(g.hyperparameters, float)[X.shape[1] + 1])}
'''
new = '''        r["held_pred"] = {"m": m.tolist(), "s": sd.tolist(), "y": np.asarray(yh, float).tolist(), "noise_var": float(np.asarray(g.hyperparameters, float)[X.shape[1] + 1]),
                          "v": (None if v_held is None else np.asarray(v_held, float).tolist())}
'''
assert s.count(old) == 1; s = s.replace(old, new)

p.write_text(s, encoding="utf-8"); print("gpfit_common patched (additive)")
