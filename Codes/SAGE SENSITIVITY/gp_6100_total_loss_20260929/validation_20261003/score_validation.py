# -*- coding: utf-8 -*-
"""Score the validation runs by the definitions V0 to V6 and the predictions P-VAL-1 to 6 of VALIDATION_PROTOCOL.md, as amended in
AMENDMENTS.md after the reviewer's protocol review (FROM-DELL17-824).

Written by Sage 27 (the Asus lane) on STEVE_ASUS, 2026-10-03. First version 17:41 (sha a5b0300f, after the freeze of 17:36:07); this
version, about 18:00, carries the review's seven amendments and the made-up-data test with planted failures. No validation fleet had
been run when either was written. The protocol's text and AMENDMENTS.md decide; this file only computes what they define. It reads the
validation runs and the saved final models of each emulator named with --emulators. It fits nothing and simulates nothing.

What the amendments changed here (numbers as in the review):
  1  an input seen in ONE environment never gets the reading "emulator low" (the mean of absolute single-environment slopes overstates
     the absolute mean slope); where blocks E or E2 give three environments, the slope is averaged over them first and the standardized
     difference carries the environment standard error;
  2  environment variance is read per class of location (retired, transition, operating), never pooled over classes; a class in which
     the variance is exactly zero everywhere gets no reading;
  3  the plateau inference is the reviewer's at half-width 0.01: a zero at 0.05 confirms it; a non-zero at 0.05 leaves it OPEN until
     the contingent pair at 0.01 (block G) is run; the emulator's statistic is reported at both steps. P-VAL-2 stays as written (0.05);
  4  step pairs (block S): the step-stability rule below;
  5  the sweep reading is "no rise observed at these settings at steps of one eighth of the range"; total variation beside net change;
  6  the container temperature noise (mean and SD in every environment record) must agree to 1e-9 within an environment group;
  7  block D's edge pairs are summarized apart from block A everywhere.
ADDED after FROM-DELL17-825 (the reviewer, before the freeze was amended):
  A  a known-answer control of the emulator path: at each arm's 60 holdout settings, mapped by the same value_to_unit the design
     builder uses, each final model must return the posterior mean and latent SD its own fit record stored, to 1e-8, or nothing is scored;
  B  the slope in sigma_manufacturing_quality depends on the fleet's quality draws, so environment replicates alone never give it the
     reading "emulator low"; with block F (two further fleet seeds) its slope is averaged over three fleet draws as well and the
     standardized difference carries the fleet standard error; each fleet draw's mean and SD of the quality draws are reported;
  C  under replicates, "emulator low" also needs standardized differences beyond 2 at a majority of that input's locations; else
     the reading is "not concluded".
PRIMARY COMPARISONS (review item c): restricted mean service life, both arms, ten inputs, the strict-refit emulator: 20 readings, of
which about 2 fall outside a 90 percent interval by chance. Every other reading is secondary and labelled so.
STEP-STABILITY RULE (fixed before any run): at a location, the simulator slope of a response in an input is step-stable if the slopes
at half-widths 0.01 and 0.02 each differ from the slope at 0.05 by no more than the larger of 20 percent of its absolute value and a
floor (0.25 years per full range for restricted mean life, 0.01 per full range for the share operating). Read for those two responses.

Run from Codes with the gpCAM environment:
  _env/gpcam_env/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/validation_20261003/score_validation.py" --blocks R,C,D,A,B,E,E2,S
  --synthetic-test   made-up records from a known function: first clean (stream, reproduction, sweep and plateau checks must all hold),
                     then with six planted failures (each must be caught). Writes SYNTHETIC_TEST.json; its numbers are never cited.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pickle
import platform
import sys
import time
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "4")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import chi2, norm  # noqa: E402

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
SENS = CAMPAIGN.parent
sys.path.insert(0, str(SENS / "gp_replacement_20260923"))      # for unpickling the noise classes of the saved models only
ARMS = ("static", "evolving")
RESP = {"rmst": ("rmst_years", False, "var_rmst_years"), "sd": ("sd_life_years", False, "var_sd_life_years"), "p05": ("p05_life_years", False, "var_p05_life_years"),
        "logR": ("mean_revenue_usd", True, None), "frac_op": ("frac_operating_at_horizon", False, None), "logRPSY": ("revenue_per_service_year_usd", True, None)}
N_DRAWS, DRAW_SEED = 2000, 20261003
REGISTERED, REFIT_TAG = "first_block_20261003_094347", "refit_tight"
STEP_FLOOR = {"rmst": 0.25, "frac_op": 0.01}
PLANTS = {"environment": "static_A_L0_calendar_loss_scale_plus", "modules": "static_B_L0_env1", "container": "evolving_A_L1_centre", "sweep": "static_C_S0_cal5"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def refit_name() -> str | None:
    c = sorted(p.name for p in (CAMPAIGN / "fits").glob(f"first_block_{REFIT_TAG}_*") if (p / "SUMMARY.json").exists())
    return c[-1] if c else None


class Records:
    """Run records by run name: responses on the modelled scales, per-run variances, the fleet table, the environment record."""

    def __init__(self, runs: dict, names: list[str], synthetic: bool = False, plant: bool = False) -> None:
        self.runs, self.names, self.synthetic, self.plant = runs, names, synthetic, plant
        self.cache: dict = {}
        self.planted: dict = {}
        if synthetic:
            r_static = next(r for r in runs.values() if r["block"] == "R" and r["arm"] == "static")
            d_plateau = next(r for r in runs.values() if r["block"] == "D" and r.get("region") == "plateau" and r["role"] == "b" and r["arm"] == "static")
            self.planted = dict(PLANTS, reproduction=r_static["name"], plateau=d_plateau["name"]) if plant else {}

    def _synth(self, r: dict, stored: bool) -> dict:
        """A made-up simulator with the real one's stream structure: one environment draw per (arm, random_seed), modules from fleet_seed."""
        ix = {nm: self.names.index(nm) for nm in self.names}
        u = np.array(r["u"], float)
        arm, name = r["arm"], r["name"]
        P = {} if stored else {k: (v == name) for k, v in self.planted.items()}
        fs = int(r["fleet_seed"]) + (1 if P.get("modules") else 0)
        seeds = np.random.default_rng(fs).integers(0, 2 ** 31, 100)
        z = np.array([np.random.default_rng(int(s)).normal() for s in seeds])
        pos = np.array([np.random.default_rng(int(s) + 1).uniform() for s in seeds])
        eps = float(np.random.default_rng([int(r["random_seed"]), ARMS.index(arm)]).normal())
        base = 60.0 * math.exp(-1.6 * u[ix["calendar_loss_scale"]] - 0.5 * u[ix["container_baseline"]] - 0.3 * u[ix["cycle_exponent"]] - 0.25 * u[ix["cycle_anchor_ratio"]])
        base *= 1 + 0.02 * eps + 0.03 * eps * (u[ix["degradation_price_ratio"]] - 0.5)
        if r.get("region") == "plateau":
            base *= 100.0
        if P.get("sweep"):
            base *= 1.5
        life = base * np.exp(0.2 * u[ix["sigma_manufacturing_quality"]] * z) * (1 - 0.05 * pos * u[ix["vertical_temp_gradient_C"]])
        if P.get("plateau"):
            life = life * 0.002
        L = np.minimum(life, 25.0)
        if P.get("reproduction"):
            L = L * 0.999          # after the cap, so that the planted difference survives at a setting where every module is capped
        rev = 1e5 * L * (1 + 0.1 * u[ix["num_discharge_hours"]])
        y = {"rmst": float(L.mean()), "sd": float(L.std(ddof=1)), "p05": float(np.percentile(L, 5)), "logR": math.log(float(rev.mean())),
             "frac_op": float((life >= 25.0).mean()), "logRPSY": math.log(float((rev / L).mean()))}
        f = pd.DataFrame({"id": np.arange(100), "asset_seed": seeds, "vertical_pos": pos, "quality_z": z, "lifespan_years": L})
        fp = hashlib.sha256(f"{arm}:{r['random_seed']}{':planted' if P.get('environment') else ''}".encode()).hexdigest()
        env = {"market_weather_sha256": fp, "container_temperature_minus_baseline_mean_c": 0.001 * eps + (1e-6 if P.get("container") else 0.0),
               "container_temperature_minus_baseline_sd_c": 0.5 + 0.001 * abs(eps)}
        return {"y": y, "v": {"rmst": float(L.var(ddof=1) / 100), "sd": 1e-3, "p05": 1e-3, "logR": None, "frac_op": None, "logRPSY": None}, "fleet": f, "env": env,
                "horizon": 25.0, "fleet_sha256": hashlib.sha256(f.to_csv(index=False).encode()).hexdigest()}

    def exists(self, name: str) -> bool:
        r = self.runs[name]
        return self.synthetic or (HERE / f"runs_{r['arm']}" / f"summary_{name}.json").exists()

    def get(self, name: str, stored: bool = False) -> dict:
        """stored=True: the campaign's stored record that the rerun `name` of block R must reproduce."""
        key = (name, stored)
        if key in self.cache:
            return self.cache[key]
        r = self.runs[name]
        if self.synthetic:
            out = self._synth(r, stored)
        else:
            arm = r["arm"]
            base = (CAMPAIGN / f"runs_{arm}", r["stored_run"]) if stored else (HERE / f"runs_{arm}", name)
            s = json.loads((base[0] / f"summary_{base[1]}.json").read_text(encoding="utf-8"))
            q = s["responses"]
            fc = base[0] / f"fleet_{base[1]}.csv"
            ej = HERE / f"runs_{arm}" / f"env_{name}.json"
            out = {"y": {k: (math.log(float(q[sk])) if lg else float(q[sk])) for k, (sk, lg, _) in RESP.items()},
                   "v": {k: (float(q[vk]) if vk else None) for k, (_, _, vk) in RESP.items()},
                   "fleet": pd.read_csv(fc, float_precision="round_trip").sort_values("id").reset_index(drop=True),
                   "env": json.loads(ej.read_text(encoding="utf-8")) if (not stored and ej.exists()) else None, "horizon": float(q["horizon_years"]), "fleet_sha256": sha(fc)}
        self.cache[key] = out
        return out


class Emulator:
    def __init__(self, name: str) -> None:
        self.name = name
        self.models: dict = {}

    def model(self, arm: str, resp: str):
        if (arm, resp) not in self.models:
            self.models[(arm, resp)] = pickle.loads((CAMPAIGN / "fits" / self.name / "models" / f"{arm}_{resp}_final.pkl").read_bytes())
        return self.models[(arm, resp)]

    def noise_constant(self, arm: str, resp: str, D: int) -> float:
        return float(np.asarray(self.model(arm, resp).hyperparameters, float)[D + 1])

    def joint(self, arm: str, resp: str, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Latent posterior mean and covariance on the modelled scale at the rows of X."""
        g = self.model(arm, resp)
        m = np.asarray(g.posterior_mean(X)["m(x)"], float).ravel()
        cov = g.posterior_covariance(X, variance_only=False)
        S = np.asarray(cov.get("S", cov.get("S(x)")), float)
        return m, (S + S.T) / 2


def emulator_control(emus: list, wrong_mapping: bool = False) -> dict:
    """Known-answer control (FROM-DELL17-825, A). The holdout settings are mapped to the unit cube by the design builder's own function;
    Emulator.joint must then return what each fit record stored for its holdouts. wrong_mapping plants a fault (the log coordinate
    calendar_loss_scale mapped linearly) to show that the control can fail."""
    sys.path.insert(0, str(CAMPAIGN))
    import gp_campaign_6100 as camp
    cd = json.loads((CAMPAIGN / "DESIGN.json").read_text(encoding="utf-8"))
    box = json.loads((camp.CODES / cd["box_file"]).read_text(encoding="utf-8"))["coordinates"]
    names = cd["coordinate_order"]
    val = [p for p in cd["points"] if p["role"] == "val"]
    X = np.array([[camp.value_to_unit(box[nm], p["coordinates"][nm]) for nm in names] for p in val], float)
    if wrong_mapping:
        j = names.index("calendar_loss_scale")
        lo, hi = box["calendar_loss_scale"]["bounds"]
        X[:, j] = [(p["coordinates"]["calendar_loss_scale"] - lo) / (hi - lo) for p in val]
    out: dict = {"tolerance": 1e-8, "holdout_settings": len(val), "planted_wrong_mapping": wrong_mapping, "models": {}}
    for e in emus:
        for arm in ARMS:
            for resp in RESP:
                hp = json.loads((CAMPAIGN / "fits" / e.name / f"fit_{arm}_{resp}_final.json").read_text(encoding="utf-8"))["held_pred"]
                m, S = e.joint(arm, resp, X)
                dm = float(np.max(np.abs(m - np.asarray(hp["m"], float))))
                ds = float(np.max(np.abs(np.sqrt(np.maximum(np.diag(S), 0.0)) - np.asarray(hp["s"], float))))
                out["models"][f"{e.name}:{arm}_{resp}"] = {"max_abs_difference_mean": dm, "max_abs_difference_sd": ds, "ok": bool(dm <= 1e-8 and ds <= 1e-8)}
    out["passes"] = bool(out["models"]) and all(v["ok"] for v in out["models"].values())
    out["largest_difference"] = max((max(v["max_abs_difference_mean"], v["max_abs_difference_sd"]) for v in out["models"].values()), default=None)
    return out


def expected_abs(m: float, s: float) -> float:
    s = max(s, 1e-300)
    return float(s * math.sqrt(2 / math.pi) * math.exp(-0.5 * (m / s) ** 2) + m * (1 - 2 * norm.cdf(-m / s)))


def emu_slope(e: Emulator, arm: str, resp: str, ua: list, ub: list, du: float) -> dict:
    m, S = e.joint(arm, resp, np.array([ua, ub], float))
    dm = (m[1] - m[0]) / du
    ds = math.sqrt(max(S[0, 0] + S[1, 1] - 2 * S[0, 1], 0.0)) / abs(du)
    return {"slope_mean": float(dm), "slope_sd": float(ds), "expected_abs_slope": expected_abs(dm, ds)}


def pair_rows(pairs: list[dict], rec: Records, emus: list[Emulator], arm: str) -> list[dict]:
    """pairs: {a, b, ua, ub, du, tags}. The simulator slope and each emulator's posterior of the same difference, per response."""
    out = []
    for p in pairs:
        A, B = rec.get(p["a"]), rec.get(p["b"])
        row = {**p["tags"], "arm": arm, "a": p["a"], "b": p["b"], "du": p["du"], "sim": {}, "emu": {e.name: {} for e in emus}}
        for resp in RESP:
            sl = (B["y"][resp] - A["y"][resp]) / p["du"]
            row["sim"][resp] = {"ya": A["y"][resp], "yb": B["y"][resp], "slope": sl}
            for e in emus:
                es = emu_slope(e, arm, resp, p["ua"], p["ub"], p["du"])
                es["z"] = (sl - es["slope_mean"]) / es["slope_sd"] if es["slope_sd"] > 0 else None
                row["emu"][e.name][resp] = es
        out.append(row)
    return out


def mean_abs_stat(pairs: list[dict], e: Emulator, arm: str, resp: str) -> dict:
    """Posterior of the mean absolute slope over the given pairs, from N_DRAWS joint draws over all their end points."""
    X = np.array([p["ua"] for p in pairs] + [p["ub"] for p in pairs], float)
    n = len(pairs)
    du = np.array([p["du"] for p in pairs], float)
    m, S = e.joint(arm, resp, X)
    L = np.linalg.cholesky(S + 1e-10 * np.eye(len(m)))
    Z = m[None, :] + (L @ np.random.default_rng(DRAW_SEED).standard_normal((len(m), N_DRAWS))).T
    stat = np.abs((Z[:, n:] - Z[:, :n]) / du[None, :]).mean(axis=1)
    return {"posterior_mean": float(stat.mean()), "p05": float(np.quantile(stat, 0.05)), "p95": float(np.quantile(stat, 0.95)),
            "abs_slope_of_posterior_mean": float(np.abs((m[n:] - m[:n]) / du).mean())}


def score(d: dict, supp_runs: list, blocks: list[str], emus: list[Emulator], rec: Records, primary_emulator: str | None) -> dict:
    names = d["coordinate_order"]
    D, hi = len(names), names.index("num_discharge_hours")
    runs = [r for r in d["runs"] + supp_runs if r["block"] in blocks and (r["block"] != "G" or rec.exists(r["name"]))]
    byname = rec.runs
    cls = {f"{arm}_A_{x['location']}": x["class"] for x in d["A_locations"] for arm in ARMS}
    R = lambda r: rec.get(r["name"])   # noqa: E731
    out: dict = {}

    # ---- V0 streams (amendment 6: the container noise too)
    v0 = {"environment_groups": 0, "environment_groups_failing": [], "container_noise_groups_failing": [], "module_groups": 0, "module_groups_failing": [], "runs_without_environment_record": 0}
    for arm in ARMS:
        by_rs: dict = {}
        by_fs: dict = {}
        for r in (x for x in runs if x["arm"] == arm):
            by_rs.setdefault(r["random_seed"], []).append(r)
            by_fs.setdefault(r["fleet_seed"], []).append(r)
        for rs, g in by_rs.items():
            envs = [R(r)["env"] for r in g if R(r)["env"] is not None]
            v0["runs_without_environment_record"] += len(g) - len(envs)
            v0["environment_groups"] += 1
            if len({e["market_weather_sha256"] for e in envs}) > 1:
                v0["environment_groups_failing"].append({"arm": arm, "random_seed": rs})
            for k in ("container_temperature_minus_baseline_mean_c", "container_temperature_minus_baseline_sd_c"):
                vals = [e[k] for e in envs]
                if vals and max(vals) - min(vals) >= 1e-9:
                    v0["container_noise_groups_failing"].append({"arm": arm, "random_seed": rs, "statistic": k, "spread": max(vals) - min(vals)})
        for fs, g in by_fs.items():
            f0, ok = R(g[0])["fleet"], True
            for r in g[1:]:
                f = R(r)["fleet"]
                ok &= all(np.array_equal(f0[c].to_numpy(), f[c].to_numpy()) for c in ("id", "asset_seed", "vertical_pos"))
                z0, z1 = f0.quality_z.to_numpy(float), f.quality_z.to_numpy(float)
                both = np.isfinite(z0) & np.isfinite(z1)
                ok &= bool(np.all(np.abs(z0[both] - z1[both]) < 1e-9))
            v0["module_groups"] += 1
            if not ok:
                v0["module_groups_failing"].append({"arm": arm, "fleet_seed": fs})
    v0["holds"] = not v0["environment_groups_failing"] and not v0["module_groups_failing"] and not v0["container_noise_groups_failing"] and v0["runs_without_environment_record"] == 0
    out["V0_streams"] = v0

    # ---- V1 reproduction
    v1 = [{"run": r["name"], "identical": R(r)["fleet_sha256"] == rec.get(r["name"], stored=True)["fleet_sha256"],
           "stored_table_is_the_one_the_design_recorded": rec.synthetic or rec.get(r["name"], stored=True)["fleet_sha256"] == r["stored_fleet_table_sha256"]} for r in runs if r["block"] == "R"]
    out["V1_reproduction"] = {"reruns": v1, "holds": bool(v1) and all(x["identical"] and x["stored_table_is_the_one_the_design_recorded"] for x in v1)}

    # ---- V2 sweeps along the calendar-loss scale (amendment 5: wording and total variation)
    v2: dict = {"sweeps": [], "steps": 0, "rises_share_operating": 0, "rises_restricted_mean_life": 0,
                "reading_if_no_rise": "no rise observed at four settings at steps of one eighth of the range; a rise inside a step or elsewhere in the box is not excluded"}
    tv = lambda y: {"total_variation": float(np.abs(np.diff(y)).sum()), "net_change": float(abs(y[-1] - y[0]))}   # noqa: E731
    for arm in ARMS:
        for g in sorted({r["group"] for r in runs if r["block"] == "C" and r["arm"] == arm}):
            sw = sorted((r for r in runs if r["group"] == g and r["block"] == "C"), key=lambda r: r["sweep_index"])
            X = np.array([r["u"] for r in sw], float)
            fo = np.array([R(r)["y"]["frac_op"] for r in sw]); rm = np.array([R(r)["y"]["rmst"] for r in sw])
            life = np.array([np.minimum(R(r)["fleet"].lifespan_years.to_numpy(float), R(r)["horizon"]) for r in sw])
            item = {"arm": arm, "group": g, "calendar_loss_scale": [r["coordinates"]["calendar_loss_scale"] for r in sw], "share_operating": fo.tolist(), "restricted_mean_life": rm.tolist(),
                    "steps_share_operating": np.diff(fo).tolist(), "steps_restricted_mean_life": np.diff(rm).tolist(),
                    "modules_whose_capped_life_rises_per_step": (np.diff(life, axis=0) > 0).sum(axis=1).tolist(),
                    "simulator": {"share_operating": tv(fo), "restricted_mean_life": tv(rm)}, "emulators": {}}
            v2["steps"] += len(sw) - 1
            v2["rises_share_operating"] += int((np.diff(fo) > 0).sum()); v2["rises_restricted_mean_life"] += int((np.diff(rm) > 0).sum())
            for e in emus:
                item["emulators"][e.name] = {}
                for resp, ysim in (("frac_op", fo), ("rmst", rm)):
                    m, S = e.joint(arm, resp, X)
                    vrun = np.array([(R(r)["v"][resp] or 0.0) for r in sw])
                    sp = np.sqrt(np.maximum(np.diag(S), 0) + e.noise_constant(arm, resp, D) + vrun)
                    item["emulators"][e.name][resp] = {"posterior_mean": m.tolist(), "steps_at_which_the_mean_rises": int((np.diff(m) > 0).sum()), **tv(m),
                                                       "simulator_values_inside_95pct_predictive_interval": int((np.abs(ysim - m) <= 1.959964 * sp).sum()), "of": len(sw)}
            v2["sweeps"].append(item)
    v2["no_rise_observed_share_operating"] = v2["steps"] > 0 and v2["rises_share_operating"] == 0
    v2["no_rise_observed_restricted_mean_life"] = v2["steps"] > 0 and v2["rises_restricted_mean_life"] == 0
    out["V2_sweeps"] = v2

    # ---- pairs around stored training settings (blocks D and G)
    def d_pairs(arm: str, block: str, want) -> list[dict]:
        ps = []
        for g in sorted({r["group"] for r in runs if r["block"] == block and r["arm"] == arm}):
            for w in d["weak_inputs"]:
                ab = {r["role"]: r for r in runs if r["group"] == g and r["coordinate"] == w and r["block"] == block}
                if len(ab) == 2 and want(ab["a"]["region"]):
                    j = names.index(w)
                    ps.append({"a": ab["a"]["name"], "b": ab["b"]["name"], "ua": ab["a"]["u"], "ub": ab["b"]["u"], "du": ab["b"]["u"][j] - ab["a"]["u"][j],
                               "tags": {"block": block, "region": ab["a"]["region"], "setting": g, "coordinate": w, "centre_u": ab["a"]["centre_u"]}})
        return ps

    zero = lambda row: bool(row["sim"]["rmst"]["slope"] == 0.0 and row["sim"]["frac_op"]["slope"] == 0.0)   # noqa: E731
    v3: dict = {"pairs": [], "pairs_at_half_width_0.01 (block G)": [], "settings": {}}
    v4: dict = {"pairs_block_A (new locations)": [], "pairs_block_D_edge (at training settings; kept apart)": [], "by_input": [], "leading_sign_agreement": [],
                "rankings": {}, "second_differences": [], "standardized_differences": {}}
    for arm in ARMS:
        g_rows = {(row["setting"], row["coordinate"]): row for row in pair_rows(d_pairs(arm, "G", lambda reg: True), rec, emus, arm)} if "G" in blocks else {}
        v3["pairs_at_half_width_0.01 (block G)"] += list(g_rows.values())
        for row in pair_rows(d_pairs(arm, "D", lambda reg: reg == "plateau"), rec, emus, arm) if "D" in blocks else []:
            A, B = rec.get(row["a"]), rec.get(row["b"])
            row["every_module_operating_in_both"] = bool(A["y"]["frac_op"] == 1.0 and B["y"]["frac_op"] == 1.0)
            row["exact_zero_at_half_width_0.05"] = zero(row)
            g = g_rows.get((row["setting"], row["coordinate"]))
            row["reviewer_inference_at_0.01"] = ("confirmed (zero at 0.05, the wider step)" if row["exact_zero_at_half_width_0.05"] else
                                                 "OPEN: rerun this pair at 0.01 (block G)" if g is None else
                                                 "confirmed (zero at 0.01)" if zero(g) else "refuted at 0.01")
            j, cu, ua = names.index(row["coordinate"]), row["centre_u"], list(byname[row["a"]]["u"])
            a01 = min(max(cu - 0.01, 0.0), 0.98)
            u_lo, u_hi = list(ua), list(ua)
            u_lo[j], u_hi[j] = a01, a01 + 0.02
            for e in emus:
                for resp in ("rmst", "frac_op"):
                    row["emu"][e.name][resp]["expected_abs_slope_at_half_width_0.01"] = emu_slope(e, arm, resp, u_lo, u_hi, 0.02)["expected_abs_slope"]
            v3["settings"].setdefault(row["setting"], []).append(row["reviewer_inference_at_0.01"])
            v3["pairs"].append(row)
        if "D" in blocks:
            v4["pairs_block_D_edge (at training settings; kept apart)"] += pair_rows(d_pairs(arm, "D", lambda reg: reg != "plateau"), rec, emus, arm)
        if "A" not in blocks:
            continue
        locs = sorted({r["group"] for r in runs if r["block"] == "A" and r["arm"] == arm})
        per_input: dict = {nm: [] for nm in names}
        for g in locs:
            star = [r for r in runs if r["group"] == g and r["block"] == "A"]
            centre = next(r for r in star if r["role"] == "centre")
            for nm in names:
                j = names.index(nm)
                if nm == "num_discharge_hours":
                    lv = {r["u"][hi]: r for r in star if r["role"] == "centre" or r["coordinate"] == nm}
                    lo, up = lv[0.0], lv[1.0]
                else:
                    lo = next(r for r in star if r["coordinate"] == nm and r["role"] == "minus"); up = next(r for r in star if r["coordinate"] == nm and r["role"] == "plus")
                    yc, ym, yp = R(centre)["y"], R(lo)["y"], R(up)["y"]
                    v4["second_differences"].append({"arm": arm, "location": g, "coordinate": nm, **{resp: (yp[resp] - 2 * yc[resp] + ym[resp]) / (centre["u"][j] - lo["u"][j]) ** 2 for resp in RESP}})
                # further environments of the same pair (blocks E and E2 share the group name E_L<i>_env<k>)
                env_sets = []
                for eg in sorted({r["group"] for r in runs if r["block"] in ("E", "E2") and r["group"].startswith(g.replace("_A_", "_E_") + "_env")}):
                    ab = {r["role"]: r for r in runs if r["group"] == eg and r["coordinate"] == nm and r["block"] in ("E", "E2")}
                    if len(ab) == 2:
                        env_sets.append((ab["minus"]["name"], ab["plus"]["name"]))
                fleet_sets = []
                for fg in sorted({r["group"] for r in runs if r["block"] == "F" and r.get("location_group") == g and r["coordinate"] == nm}):
                    ab = {r["role"]: r for r in runs if r["group"] == fg and r["block"] == "F"}
                    if len(ab) == 2:
                        fleet_sets.append((ab["minus"]["name"], ab["plus"]["name"]))
                per_input[nm].append({"a": lo["name"], "b": up["name"], "ua": lo["u"], "ub": up["u"], "du": up["u"][j] - lo["u"][j], "further_environments": env_sets, "further_fleets": fleet_sets,
                                      "tags": {"block": "A", "location": g, "class": cls.get(g), "coordinate": nm}})
        sim_rank: dict = {resp: {} for resp in RESP}
        emu_rank: dict = {e.name: {resp: {} for resp in RESP} for e in emus}
        for nm in names:
            rows = pair_rows(per_input[nm], rec, emus, arm)
            for row, p in zip(rows, per_input[nm]):
                row["slopes_by_environment"] = {resp: [row["sim"][resp]["slope"]] + [(rec.get(b)["y"][resp] - rec.get(a)["y"][resp]) / p["du"] for a, b in p["further_environments"]] for resp in RESP}
                if p["further_fleets"]:
                    row["slopes_by_fleet (one environment)"] = {resp: [row["sim"][resp]["slope"]] + [(rec.get(b)["y"][resp] - rec.get(a)["y"][resp]) / p["du"] for a, b in p["further_fleets"]] for resp in RESP}
                if nm == "sigma_manufacturing_quality":
                    zq = [rec.get(x)["fleet"].quality_z.to_numpy(float) for x in [p["b"]] + [b for _, b in p["further_fleets"]]]
                    row["quality_draws_mean_and_sd_by_fleet"] = [[float(np.nanmean(z)), float(np.nanstd(z, ddof=1))] for z in zq]
            v4["pairs_block_A (new locations)"] += rows
            multi = [i for i, p in enumerate(per_input[nm]) if len(p["further_environments"]) >= 2]
            for resp in RESP:
                one_env = float(np.mean([abs(t["sim"][resp]["slope"]) for t in rows]))
                sim_rank[resp][nm] = one_env
                item = {"arm": arm, "coordinate": nm, "response": resp, "locations": len(rows), "simulator_mean_abs_slope_one_environment": one_env, "emulators": {}}
                est, se2 = {}, {}
                for i in multi:
                    sl = np.array(rows[i]["slopes_by_environment"][resp])
                    est[i], se2[i] = float(sl.mean()), float(sl.var(ddof=1) / len(sl))
                    fl_ = rows[i].get("slopes_by_fleet (one environment)")
                    if fl_:            # two one-way averages minus the common cell: the mean over environments and over fleet draws
                        sf = np.array(fl_[resp])
                        est[i] += float(sf.mean() - sf[0])
                        se2[i] += float(sf.var(ddof=1) / len(sf))
                has_fleets = bool(multi) and all("slopes_by_fleet (one environment)" in rows[i] for i in multi)
                if multi:
                    item["locations_with_three_environments"] = [rows[i]["location"] for i in multi]
                    item["fleet_replicates_at_those_locations"] = has_fleets
                    item["simulator_mean_abs_of_environment_averaged_slope"] = float(np.mean([abs(est[i]) for i in multi]))
                    item["replicate_averaged_slope_by_location"] = {rows[i]["location"]: {"slope": est[i], "standard_error": math.sqrt(se2[i])} for i in multi}
                for e in emus:
                    s1 = mean_abs_stat(per_input[nm], e, arm, resp)
                    emu_rank[e.name][resp][nm] = s1["posterior_mean"]
                    rd = "consistent" if s1["p05"] <= one_env <= s1["p95"] else ("emulator high" if one_env < s1["p05"] else "not concluded: one environment (amendment 1)")
                    ent = {"one_environment": {**s1, "reading": rd}}
                    if multi:
                        s3 = mean_abs_stat([per_input[nm][i] for i in multi], e, arm, resp)
                        v = item["simulator_mean_abs_of_environment_averaged_slope"]
                        zs = [float((est[i] - rows[i]["emu"][e.name][resp]["slope_mean"]) / math.sqrt(rows[i]["emu"][e.name][resp]["slope_sd"] ** 2 + se2[i])) for i in multi]
                        if s3["p05"] <= v <= s3["p95"]:
                            rd3 = "consistent"
                        elif v < s3["p05"]:
                            rd3 = "emulator high"
                        elif nm == "sigma_manufacturing_quality" and not has_fleets:
                            rd3 = "not concluded: the slope in the quality spread depends on the fleet's draws and no fleet replicate was run (825 B)"
                        elif sum(1 for z in zs if abs(z) > 2) * 2 > len(zs):
                            rd3 = "emulator low"
                        else:
                            rd3 = "not concluded: standardized differences beyond 2 at fewer than a majority of locations (825 C)"
                        ent["three_environments"] = {**s3, "reading": rd3, "standardized_differences_with_replicate_standard_error": zs}
                    ent["primary"] = bool(resp == "rmst" and e.name == primary_emulator)
                    ent["reading_used"] = ent["three_environments"]["reading"] if multi else rd
                    item["emulators"][e.name] = ent
                v4["by_input"].append(item)
            if nm in d["leading_inputs"]:
                for e in emus:
                    v4["leading_sign_agreement"].append({"arm": arm, "coordinate": nm, "emulator": e.name, **{
                        resp: int(sum(1 for t in rows if np.sign(t["sim"][resp]["slope"]) == np.sign(t["emu"][e.name][resp]["slope_mean"]))) for resp in RESP}, "of": len(rows)})
        order = lambda dct: sorted(dct, key=lambda k: -dct[k])   # noqa: E731
        v4["rankings"][arm] = {resp: {"simulator_one_environment": order(sim_rank[resp]), "simulator_mean_abs_slope": sim_rank[resp],
                                      **{e.name: order(emu_rank[e.name][resp]) for e in emus}} for resp in RESP}
    for label in ("pairs_block_A (new locations)", "pairs_block_D_edge (at training settings; kept apart)"):
        for e in emus:
            for resp in RESP:
                zs = np.array([t["emu"][e.name][resp]["z"] for t in v4[label] if t["emu"][e.name][resp]["z"] is not None], float)
                v4["standardized_differences"][f"{label} | {e.name} | {resp}"] = {"n": int(len(zs)), "beyond_2": int((np.abs(zs) > 2).sum()), "beyond_3": int((np.abs(zs) > 3).sum()),
                                                                                    "note": "one environment per pair; the environment-to-environment part of a slope is not in the emulator's SD"}
    v3["reviewer_inference_confirmed_at_every_plateau_setting"] = bool(v3["settings"]) and all(all(x.startswith("confirmed") for x in v) for v in v3["settings"].values())
    v3["pairs_open (need block G)"] = [[row["a"].replace("_D_plateau_", "_G_plateau_"), row["b"].replace("_D_plateau_", "_G_plateau_")] for row in v3["pairs"] if row["reviewer_inference_at_0.01"].startswith("OPEN")]
    out["V3_plateau"] = v3
    prim = [(x["arm"], x["coordinate"], x["emulators"][primary_emulator]["reading_used"]) for x in v4["by_input"] if primary_emulator in x["emulators"] and x["response"] == "rmst"]
    v4["primary_comparisons"] = {"emulator": primary_emulator, "response": "rmst", "readings": prim, "count": len(prim), "not_consistent": [p for p in prim if p[2] != "consistent"],
                                 "note": "at 90 percent about one reading in ten falls outside by chance (about 2 of 20)"}
    out["V4_finite_differences"] = v4

    # ---- V4b step pairs (block S; amendment 4)
    v4b = []
    if "S" in blocks and "A" in blocks:
        for arm in ARMS:
            for g in sorted({r["group"] for r in runs if r["block"] == "S" and r["arm"] == arm}):
                for nm in sorted({r["coordinate"] for r in runs if r["block"] == "S" and r["group"] == g}):
                    j = names.index(nm)
                    item = {"arm": arm, "location": g, "coordinate": nm, "slopes": {}, "step_stable": {}}
                    members = {0.05: {r["role"]: r for r in runs if r["block"] == "A" and r["group"] == g and r["coordinate"] == nm}}
                    for hw in sorted({r["half_width"] for r in runs if r["block"] == "S" and r["group"] == g and r["coordinate"] == nm}):
                        members[hw] = {r["role"]: r for r in runs if r["block"] == "S" and r["group"] == g and r["coordinate"] == nm and r["half_width"] == hw}
                    for resp in ("rmst", "frac_op"):
                        sl = {hw: (R(ab["plus"])["y"][resp] - R(ab["minus"])["y"][resp]) / (ab["plus"]["u"][j] - ab["minus"]["u"][j]) for hw, ab in members.items()}
                        tol = max(0.2 * abs(sl[0.05]), STEP_FLOOR[resp])
                        item["slopes"][resp] = {str(k): v for k, v in sorted(sl.items())}
                        item["step_stable"][resp] = bool(all(abs(sl[hw] - sl[0.05]) <= tol for hw in sl if hw != 0.05))
                        item.setdefault("emulator_expected_abs_slope", {})[resp] = {e.name: {str(hw): emu_slope(e, arm, resp, ab["minus"]["u"], ab["plus"]["u"], ab["plus"]["u"][j] - ab["minus"]["u"][j])["expected_abs_slope"]
                                                                                             for hw, ab in sorted(members.items())} for e in emus}
                    v4b.append(item)
    out["V4b_step_pairs"] = v4b

    # ---- V5 environment-only variance, per class (amendment 2)
    v5: dict = {"by_location": [], "by_class": []}
    if "B" in blocks and "A" in blocks:
        for arm in ARMS:
            var: dict = {}
            for g in sorted({r["group"] for r in runs if r["block"] == "B" and r["arm"] == arm}):
                reps = [r for r in runs if r["group"] == g and r["block"] == "B"]
                five = [byname[reps[0]["centre_run"]]] + reps
                c = cls.get(g.replace("_B_", "_A_"))
                item = {"arm": arm, "group": g, "class": c, "n": len(five), "every_module_operating_in_every_environment": bool(all(R(r)["y"]["frac_op"] == 1.0 for r in five))}
                for resp in RESP:
                    y = np.array([R(r)["y"][resp] for r in five])
                    item[resp] = {"variance": float(y.var(ddof=1)), "sd": float(y.std(ddof=1)), "mean_per_run_sampling_variance": (float(np.mean([R(r)["v"][resp] for r in five])) if RESP[resp][2] else None)}
                    var.setdefault((c, resp), []).append((float(y.var(ddof=1)), len(five) - 1))
                v5["by_location"].append(item)
            for (c, resp), vs in sorted(var.items()):
                dof = sum(k for _, k in vs)
                pooled = sum(v * k for v, k in vs) / dof
                item = {"arm": arm, "class": c, "response": resp, "locations": len(vs), "variances": [v for v, _ in vs], "class_variance": pooled, "degrees_of_freedom": dof, "emulators": {}}
                if pooled == 0.0:
                    item["reading"] = "exactly zero at every location of the class: no reading"
                else:
                    lo, up = dof * pooled / chi2.ppf(0.975, dof), dof * pooled / chi2.ppf(0.025, dof)
                    item["interval95 (assumes one variance within the class)"] = [float(lo), float(up)]
                    for e in emus:
                        k = e.noise_constant(arm, resp, D)
                        item["emulators"][e.name] = {"learned_noise_constant": k, "reading": "understates" if lo > k else "consistent or conservative"}
                v5["by_class"].append(item)
    out["V5_environment_variance"] = v5

    # ---- V6 paired slopes across environments (blocks E and E2)
    v6 = []
    for row in v4["pairs_block_A (new locations)"]:
        if len(row["slopes_by_environment"]["rmst"]) >= 2:
            v6.append({"arm": row["arm"], "location": row["location"], "class": row["class"], "coordinate": row["coordinate"], "environments": len(row["slopes_by_environment"]["rmst"]),
                       "slopes_by_fleet (one environment)": row.get("slopes_by_fleet (one environment)"), "quality_draws_mean_and_sd_by_fleet": row.get("quality_draws_mean_and_sd_by_fleet"),
                       **{resp: {"slopes": row["slopes_by_environment"][resp], "mean": float(np.mean(row["slopes_by_environment"][resp])), "sd": float(np.std(row["slopes_by_environment"][resp], ddof=1))} for resp in RESP}})
    out["V6_pairs_across_environments"] = v6

    # ---- predictions (as written in the protocol)
    P: dict = {"P-VAL-1": {"held": out["V1_reproduction"]["holds"]},
               "P-VAL-2": {"held": bool(v3["pairs"]) and all(r["exact_zero_at_half_width_0.05"] for r in v3["pairs"]), "read_at": "half-width 0.05, as written",
                           "reviewer_inference_at_0.01": {k: v for k, v in v3["settings"].items()}},
               "P-VAL-3": {"held": v2["steps"] > 0 and v2["rises_share_operating"] == 0 and v2["rises_restricted_mean_life"] == 0, "steps": v2["steps"],
                           "rises_share_operating": v2["rises_share_operating"], "rises_restricted_mean_life": v2["rises_restricted_mean_life"]}}
    if v4["rankings"]:
        P["P-VAL-4"] = {"held": all(set(v4["rankings"][arm]["rmst"]["simulator_one_environment"][:4]) == set(d["leading_inputs"]) for arm in ARMS),
                        "simulator_top_four": {arm: v4["rankings"][arm]["rmst"]["simulator_one_environment"][:4] for arm in ARMS}}
        tab = {"static": {"degradation_price_ratio": 1.118, "sigma_manufacturing_quality": 1.012, "cycle_depth_slope": 0.846, "eta_bol": 0.798},
               "evolving": {"degradation_price_ratio": 0.748, "sigma_manufacturing_quality": 1.000, "cycle_depth_slope": 0.885, "eta_bol": 0.799}}
        cmp = {arm: {w: {"simulator": v4["rankings"][arm]["rmst"]["simulator_mean_abs_slope"][w], "tabulated": tab[arm][w]} for w in d["weak_inputs"]} for arm in ARMS}
        P["P-VAL-5"] = {"held": all(c["simulator"] < c["tabulated"] for arm in ARMS for c in cmp[arm].values()), "comparisons": cmp,
                        "note": "as written: one environment per location, which biases the simulator's value upward (amendment 1), so a failure here is not evidence against the tabulated values"}
    if v5["by_location"]:
        sds = {x["group"]: x["rmst"]["sd"] for x in v5["by_location"]}
        P["P-VAL-6"] = {"held": all(v < 0.5 for v in sds.values()), "sd_of_restricted_mean_life_over_five_environments": sds}
    out["predictions"] = P
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--blocks", default="R,C,D,A,B")
    ap.add_argument("--emulators", default="")
    ap.add_argument("--synthetic-test", action="store_true")
    a = ap.parse_args()
    d = json.loads((HERE / "VALIDATION_DESIGN.json").read_text(encoding="utf-8"))
    sps = sorted(HERE.glob("VALIDATION_SUPPLEMENT_*.json"))
    supp_runs = [r for sp in sps for r in json.loads(sp.read_text(encoding="utf-8"))["runs"]]
    byname = {r["name"]: r for r in d["runs"] + supp_runs}
    rf = refit_name()
    wanted = [n for n in a.emulators.split(",") if n] or [REGISTERED] + ([rf] if rf else [])
    emus = [Emulator(n) for n in wanted if (CAMPAIGN / "fits" / n / "SUMMARY.json").exists()]
    primary = rf if rf in [e.name for e in emus] else None
    head = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "emulators": [e.name for e in emus], "primary_emulator (the strict refit)": primary,
            "emulators_asked_for_and_not_found": [n for n in wanted if n not in [e.name for e in emus]], "design_sha256": sha(HERE / "VALIDATION_DESIGN.json"),
            "supplement_sha256": {sp.name: sha(sp) for sp in sps}, "protocol_sha256": sha(HERE / "VALIDATION_PROTOCOL.md"), "scorer_sha256": sha(Path(__file__).resolve())}
    head["emulator_known_answer_control"] = emulator_control(emus)
    if a.synthetic_test:
        blocks = ["R", "C", "D", "A", "B", "E", "E2", "S", "F", "G"]
        clean = score(d, supp_runs, blocks, emus, Records(byname, d["coordinate_order"], synthetic=True), primary)
        rec_p = Records(byname, d["coordinate_order"], synthetic=True, plant=True)
        bad = score(d, supp_runs, blocks, emus, rec_p, primary)
        pl = rec_p.planted
        bn = lambda k: byname[pl[k]]   # noqa: E731
        counts = [clean["V2_sweeps"]["steps"], len(clean["V3_plateau"]["pairs"]), len(clean["V3_plateau"]["pairs_at_half_width_0.01 (block G)"]),
                  len(clean["V4_finite_differences"]["pairs_block_A (new locations)"]), len(clean["V4_finite_differences"]["pairs_block_D_edge (at training settings; kept apart)"]),
                  len(clean["V4b_step_pairs"]), len(clean["V5_environment_variance"]["by_location"]), len(clean["V6_pairs_across_environments"])]
        checks = {
            "clean: streams hold": clean["V0_streams"]["holds"], "clean: reproduction holds": clean["V1_reproduction"]["holds"],
            "clean: no rise along the sweeps": clean["V2_sweeps"]["no_rise_observed_share_operating"] and clean["V2_sweeps"]["no_rise_observed_restricted_mean_life"],
            "clean: every plateau pair exactly zero": clean["predictions"]["P-VAL-2"]["held"],
            "clean: counts (64 sweep steps, 24 plateau pairs, 24 pairs at 0.01, 120 star pairs, 32 edge pairs, 8 step items, 12 environment groups, 42 pairs seen in three environments)": counts == [64, 24, 24, 120, 32, 8, 12, 42],
            "planted environment fingerprint is caught": any(g["random_seed"] == bn("environment")["random_seed"] and g["arm"] == "static" for g in bad["V0_streams"]["environment_groups_failing"]),
            "planted module change is caught": any(g["fleet_seed"] == bn("modules")["fleet_seed"] and g["arm"] == "static" for g in bad["V0_streams"]["module_groups_failing"]),
            "planted container-noise difference is caught": any(g["random_seed"] == bn("container")["random_seed"] and g["arm"] == "evolving" for g in bad["V0_streams"]["container_noise_groups_failing"]),
            "planted reproduction failure is caught": not bad["V1_reproduction"]["holds"],
            "planted sweep rise is caught": bad["V2_sweeps"]["rises_restricted_mean_life"] >= 1 and not bad["predictions"]["P-VAL-3"]["held"],
            "planted plateau non-zero is caught and left OPEN or settled by its 0.01 pair": (not bad["predictions"]["P-VAL-2"]["held"]) and any(
                not r["exact_zero_at_half_width_0.05"] and r["b"] == pl["plateau"] for r in bad["V3_plateau"]["pairs"]),
            "emulator known-answer control holds (every final model returns its own stored holdout predictions to 1e-8)": head["emulator_known_answer_control"]["passes"],
            "the control fails under a planted wrong mapping (log coordinate mapped linearly)": not emulator_control(emus, wrong_mapping=True)["passes"],
            "clean: six quality-spread pairs carry three fleet draws": sum(1 for r in clean["V6_pairs_across_environments"] if r.get("slopes_by_fleet (one environment)")) == 6,
            "only the planted groups fail": (len(bad["V0_streams"]["environment_groups_failing"]) == 1 and len(bad["V0_streams"]["module_groups_failing"]) == 1
                                             and len({(g["arm"], g["random_seed"]) for g in bad["V0_streams"]["container_noise_groups_failing"]}) == 1),
        }
        checks = {k: bool(v) for k, v in checks.items()}
        res = {**head, "label": "SYNTHETIC TEST: made-up records from a known function; the emulator numbers in it mean nothing", "planted": pl, "checks": checks, "passes": all(checks.values()),
               "counts_measured": counts}
        (HERE / "SYNTHETIC_TEST.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
        print(json.dumps({"passes": res["passes"], "checks": checks}, indent=1))
        return 0 if res["passes"] else 2
    if not head["emulator_known_answer_control"]["passes"]:
        raise SystemExit("REFUSING to score: the emulator known-answer control failed (largest difference %s); see emulator_control()" % head["emulator_known_answer_control"]["largest_difference"])
    blocks = [b for b in a.blocks.split(",") if b]
    rec = Records(byname, d["coordinate_order"])
    absent = [r["name"] for r in d["runs"] + supp_runs if r["block"] in blocks and r["block"] != "G" and not rec.exists(r["name"])]
    if absent:
        raise SystemExit(f"REFUSING: {len(absent)} runs of blocks {blocks} have no summary yet (first: {absent[:3]}); a partial score is not written")
    out = {**head, "label": "validation score", "blocks": blocks, **score(d, supp_runs, blocks, emus, rec, primary)}
    name = f"VALIDATION_SCORE_{time.strftime('%Y%m%d_%H%M%S')}.json"
    (HERE / name).write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
    print(f"written {name}; emulators {[e.name for e in emus]}; primary {primary}")
    print(json.dumps({"V0_holds": out["V0_streams"]["holds"], "V1_holds": out["V1_reproduction"]["holds"], "predictions": {k: v["held"] for k, v in out["predictions"].items()},
                      "primary_not_consistent": out["V4_finite_differences"]["primary_comparisons"]["not_consistent"], "plateau_pairs_open": out["V3_plateau"]["pairs_open (need block G)"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
