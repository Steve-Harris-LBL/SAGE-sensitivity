"""The ruled GP training policy: a global warm start, then MCMC, with five guards.

STEVE'S RULING, 2026-09-08, ledger gp_training_method_ruled_global_then_mcmc_20260908,
on Marcus Noack's advice of the same day: "you could run a 'global' optimizer
first and then see if an MCMC can improve upon the result. However, the global
optimizer is not cheap, so use it as a warm start and not as a full-blown
optimization."

WHY THIS IS A SHARED MODULE AND NOT AN EDIT TO THREE SCRIPTS. Ticket 34 names
gp_sage_active_learning.py, boundary_contamination_check.py and
learning_curve_check.py. All three now live in
_archive_campaigns\gp\gpcam_surrogate_20260806\, and their line numbers have
moved (111, 112 and 1192 against the ticket's 101, 102 and 1072). Editing them
would change nothing that runs. The path that runs is the campaign driver, which
trains with method="mcmc" alone under Marcus's superseded 2026-08-10 instruction,
and the next campaign's driver is where the ruling has to land. Putting the
policy in one importable place means the next driver cannot implement it
differently from the one after that.

THE FIVE GUARDS, each answering a failure that has already happened here.

  G1  REFUSE AN ALL-ONES SEED. fvgp's default initialisation is a vector of
      ones, and from that start method="bo" returned the starting
      hyperparameters unchanged in all fourteen dimensions with no error
      (measured 2026-08-10, reproduced 2026-08-11 at 68 rows). Silent.

  G2  LOG THE VECTOR IN AND THE VECTOR OUT. A training pass that changes
      nothing is invisible unless both are recorded. That is how the failure
      above went unnoticed.

  G3  A FALLBACK FIRES ON NO PROGRESS, NEVER ON WALL TIME. The archived driver
      switched method on elapsed seconds, which is not the condition that
      failed.

  G4  MCMC IS A SAMPLER, NOT AN OPTIMISER. gpCAM's method="mcmc" returns the
      coordinate-wise median of the last one percent of a Metropolis chain
      (gp_training.py line 161) and keeps the whole trace in mcmc_info. So the
      returned vector is a summary of where the chain sat, and it can be WORSE
      than the warm start. Measured 2026-09-02: one chain of four was still
      climbing when its budget ran out and its reported state was 993 log
      likelihood below the control's. This module therefore compares and keeps
      the better of the two, and says which it kept.

  G5  A WARM START MUST BE WARM UNDER THE KERNEL BEING FITTED. The same day, a
      start taken from a campaign fitted with one kernel scored minus 3520
      under a different kernel where the control scored plus 6904, because the
      two kernels give the same numbers different meanings. So the objective is
      evaluated AT the warm start before anything is trained, and a start that
      scores far below what the data can support is reported rather than used
      silently.

THE GLOBAL BUDGET IS MEASURED, AND IT IS FIVE GENERATIONS. Marcus says the
global optimizer is not cheap and should be a warm start rather than a full
optimisation, which sets the shape but not the number. The number was set to 30
on 2026-09-08 by proportion, about one twentieth of the campaigns' MCMC budget,
and measured on 2026-09-09 by gp_global_budget_20260908/measure_global_budget.py
on a 900-row subset from one deterministic start: 5, 15 and 30 generations reach
a kept log marginal likelihood of 1022.308637 each, identical to six decimal
places, in 2286, 6194 and 12936 seconds, while the chain alone reaches 393.4.
So the global stage does the work the ruling assumed and five generations do all
of it. GLOBAL_MAX_ITER is 5 on Steve's ruling of 2026-09-09.

Two riders from the same measurement. The three fits differ by up to 16 percent
in their hyperparameters at identical likelihood, so the surface is a ridge and
the optimiser lands somewhere different on it each time; a vector reported from
one fit is one point on that ridge. And the arms at 60 and 120 generations were
stopped before running, so "plateau" is measured from 5 to 30 and inferred past
that. Registry: global_budget_plateau_holds_to_thirty_generations_20260909,
ridge_persists_across_three_budgets_20260909.
"""
from __future__ import annotations

import time
from typing import Any, Callable, Dict, Optional

import numpy as np

GLOBAL_MAX_ITER = 5           # generations; measured 2026-09-09, see the budget note above
GLOBAL_POP_SIZE = 20          # fvgp's default
MCMC_MAX_ITER = 3000          # used only when second_stage="mcmc" is asked for
# Stage 2 is a LOCAL optimiser from the global result, ruled by Steve 2026-09-10 on
# Marcus Noack's advice of that morning: "run the global optimizer first, and then a
# local optimizer (adam or some quasi Newton) after." His 10 August caution against
# 'local' was about a cold all-ones start; this is local from a warm one. MCMC is kept
# as an option so the two can be scored against each other on the same rows.
SECOND_STAGE = "local"
LOCAL_OPTIMIZER = "L-BFGS-B"  # the quasi-Newton he named
LOCAL_MAX_ITER = 500
LOCAL_TOLERANCE = 1e-6
ALL_ONES_TOL = 1e-12


def _objective(gpo, hps) -> float:
    """Log marginal likelihood at a hyperparameter vector, sign as gpCAM reports."""
    return float(gpo.log_likelihood(hyperparameters=np.asarray(hps, dtype=float)))


def _is_all_ones(hps) -> bool:
    """True if the start is fvgp's default in substance, not only in spelling.

    The first version tested every entry, and a vector of thirteen length
    scales at 1.0 with one noise entry at 2.34e-4 passed it on 2026-09-08 and
    went into a fit. The failure this guard exists for is the LENGTH SCALES
    sitting at 1.0; the policy does not know the layout, so it refuses when
    more than half the entries are exactly 1.0, which no deliberate start
    produces and every accidental one does."""
    a = np.asarray(hps, dtype=float)
    ones = np.abs(a - 1.0) < ALL_ONES_TOL
    return bool(ones.mean() > 0.5)


def seed_away_from_ones(bounds, rng=None) -> np.ndarray:
    """A start that is not fvgp's all-ones default: the geometric mid-point of
    each bound, which is scale-free and reproducible, nudged if it lands on ones."""
    b = np.asarray(bounds, dtype=float)
    lo = np.maximum(b[:, 0], 1e-12)
    hi = b[:, 1]
    start = np.sqrt(lo * hi)
    if _is_all_ones(start):
        start = start * 1.01
    return start


def train_ruled(gpo,
                bounds,
                init_hyperparameters=None,
                log: Optional[Callable[[str], None]] = None,
                global_max_iter: int = GLOBAL_MAX_ITER,
                mcmc_max_iter: int = MCMC_MAX_ITER,
                label: str = "",
                second_stage: str = SECOND_STAGE) -> Dict[str, Any]:
    """Train under the 2026-09-08 ruling as amended 2026-09-10, and return an
    account of what happened.

    Stage 1 is a short global warm start. Stage 2 is a local optimiser from it
    (the ruling of 2026-09-10) or, if asked, the Metropolis chain (the ruling of
    2026-09-08). Either way the better of the two stages is kept and named.

    Returns a dict carrying the vector in, the vector out, every objective, the
    second stage's account, and which stage's vector was kept. The keys the
    2026-09-08 version wrote are all still written so older readers keep working.
    """
    if second_stage not in ("local", "mcmc"):
        raise ValueError("second_stage must be 'local' or 'mcmc', got %r" % second_stage)
    say = log or (lambda s: print(s, flush=True))
    bounds = np.asarray(bounds, dtype=float)

    start = (np.asarray(init_hyperparameters, dtype=float)
             if init_hyperparameters is not None
             else seed_away_from_ones(bounds))

    # G1
    if _is_all_ones(start):
        raise ValueError(
            "GP TRAINING POLICY: refusing an all-ones start. fvgp's default "
            "initialisation returns the starting hyperparameters unchanged "
            "under some methods, with no error. Use seed_away_from_ones().")

    out: Dict[str, Any] = {"label": label,
                           "hyperparameters_in": start.tolist()}

    # G5: is the start warm under THIS kernel?
    obj_start = _objective(gpo, start)
    out["objective_at_start"] = obj_start
    say("%s  start objective %.1f, hyperparameters in %s"
        % (label, obj_start, np.array2string(start, precision=4)))

    # --- stage 1: global, short, as a warm start ---------------------------
    t0 = time.time()
    gpo.set_hyperparameters(start)
    gpo.train(hyperparameter_bounds=bounds, method="hgdl",
              init_hyperparameters=start,
              max_iter=global_max_iter, pop_size=GLOBAL_POP_SIZE)
    hps_global = np.asarray(gpo.hyperparameters, dtype=float)
    obj_global = _objective(gpo, hps_global)
    out["seconds_global"] = time.time() - t0
    out["hyperparameters_global"] = hps_global.tolist()
    out["objective_global"] = obj_global
    # G2 and G3: a pass that changed nothing is visible, and is reported as
    # no progress rather than being timed out.
    out["global_made_progress"] = bool(obj_global > obj_start + 1e-9)
    if not out["global_made_progress"]:
        say("%s  WARNING global stage made no progress: %.1f -> %.1f. The "
            "vector %s changed." % (label, obj_start, obj_global,
                                    "has not" if np.allclose(hps_global, start)
                                    else "has"))
    say("%s  global %.0fs objective %.1f -> %.1f"
        % (label, out["seconds_global"], obj_start, obj_global))

    # --- stage 2: a local optimiser from the global result (2026-09-10), or the
    # chain (2026-09-08) if asked, either one required to improve on it ---------
    t1 = time.time()
    gpo.set_hyperparameters(hps_global)
    out["second_stage"] = second_stage
    if second_stage == "local":
        gpo.train(hyperparameter_bounds=bounds, method="local",
                  init_hyperparameters=hps_global, max_iter=LOCAL_MAX_ITER,
                  tolerance=LOCAL_TOLERANCE, local_optimizer=LOCAL_OPTIMIZER)
    else:
        gpo.train(hyperparameter_bounds=bounds, method="mcmc",
                  init_hyperparameters=hps_global, max_iter=mcmc_max_iter)
    hps_mcmc = np.asarray(gpo.hyperparameters, dtype=float)
    obj_mcmc = _objective(gpo, hps_mcmc)
    # The 2026-09-08 keys are kept for every reader that already exists; when the
    # stage is local they carry the local stage's values.
    out["seconds_mcmc"] = out["seconds_second"] = time.time() - t1
    out["hyperparameters_mcmc"] = out["hyperparameters_second"] = hps_mcmc.tolist()
    out["objective_mcmc"] = out["objective_second"] = obj_mcmc

    # G4: read the trace rather than trusting the reported median. A local stage
    # has no chain, and says so rather than leaving the key absent.
    info = getattr(gpo, "mcmc_info", None) or {} if second_stage == "mcmc" else {}
    trace = {} if second_stage == "mcmc" else {"states": 0, "no_chain": True,
                                               "still_climbing_at_end": False}
    try:
        f = np.asarray(info.get("f(x)", []), dtype=float)
        x = np.asarray(info.get("x", []), dtype=float)
        if f.size:
            trace = {"states": int(f.size),
                     "objective_first": float(f[0]),
                     "objective_max": float(f.max()),
                     "objective_last": float(f[-1]),
                     "argmax_state": int(f.argmax()),
                     "still_climbing_at_end": bool(f.argmax() > 0.95 * f.size)}
            if x.size:
                acc = np.mean(np.any(np.diff(x, axis=0) != 0.0, axis=1))
                trace["acceptance_fraction"] = float(acc)
    except Exception as exc:                     # trace shape is not contractual
        trace = {"unreadable": str(exc)}
    out["mcmc_trace"] = trace
    if trace.get("still_climbing_at_end"):
        say("%s  WARNING the chain's maximum is in its last five percent: it "
            "had not settled when the budget ran out." % label)

    # G4 continued: keep the better vector and say which.
    if obj_mcmc >= obj_global:
        kept, hps_kept, obj_kept = second_stage, hps_mcmc, obj_mcmc
    else:
        kept, hps_kept, obj_kept = "global", hps_global, obj_global
        say("%s  the %s stage's result is WORSE than its warm start "
            "(%.1f against %.1f); keeping the warm start."
            % (label, second_stage, obj_mcmc, obj_global))
    gpo.set_hyperparameters(hps_kept)
    out["kept"] = kept
    out["hyperparameters_out"] = hps_kept.tolist()
    out["objective_out"] = obj_kept
    say("%s  %s %.0fs objective %.1f, kept the %s vector at %.1f"
        % (label, second_stage, out["seconds_mcmc"], obj_mcmc, kept, obj_kept))
    say("%s  hyperparameters out %s"
        % (label, np.array2string(hps_kept, precision=4)))
    return out
