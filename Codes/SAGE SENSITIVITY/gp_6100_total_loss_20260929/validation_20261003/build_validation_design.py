# -*- coding: utf-8 -*-
"""Build and freeze the design of the simulator validation runs for the 6,100 kWh GP sensitivity campaign. NOTHING IS RUN HERE.

Written by Sage 27 (the Asus lane) on STEVE_ASUS, 2026-10-03, for FROM-DELL17-821 (finite-difference pairs with common module and
environment streams; environment-only replicates with module identities fixed; separate from training and holdouts; dominant and weak
inputs, interior and cap-adjacent regions, both price scenarios) and the reviewer's three requirements in FROM-DELL17-822 (sweeps along
the calendar-loss scale; pairs where the fleet records show every module operating with margin, and at the edge of that region; settings
fixed before any emulator prediction at them is looked at). VALIDATION_PROTOCOL.md beside this file is the governing text.

This builder reads the campaign's frozen design, the SIMULATOR's records of the first block (run summaries and fleet tables) and the
parameter mapping. It does not import gpCAM, load any fitted model, or read any emulator prediction, effect or rank file, so no
setting below can have been chosen with knowledge of what an emulator predicts there. The split of the inputs into four leading and
four weak ones is a declared list (WEAK, LEADING) taken from the registered rank table of the first-block fit, which both reviews quote.

Blocks (one run = one 100-module fleet, 25 years, the campaign's own driver):
  R  reproduction: one stored first-block training fleet per arm, rerun unchanged; its fleet table must be byte-identical.
  A  stars at six new locations (two of each class by the simulator's records near them): the centre, plus and minus H on each of the
     nine continuous inputs, and the two other durations; one environment seed and one fleet seed per location, shared by both arms.
  B  environment-only replicates: the centre of every A location at four further environment seeds, the fleet seed unchanged.
  C  sweeps along the calendar-loss scale: nine points over the whole range at four settings of the other nine inputs (the reference
     setting and three new ones), one environment seed and one fleet seed per setting.
  D  pairs in each of the four weak inputs around stored first-block training settings chosen from the fleet records of each arm: three
     where every module operates at 25 years with margin (lowest final state of health at least 0.82), two where every module operates
     with little margin (lowest final state of health below 0.805), two where the first modules have retired (share operating 0.90 to
     below 1). The pair uses the training run's own seeds, so the stored fleet is its common-stream centre.
  E  OPTIONAL, separable: the calendar-loss-scale pair and the price-ratio pair of every A location at the first two further
     environment seeds of block B, so that the spread of a paired difference across environments is measured.

Run from Codes with the dv interpreter:
  _env/dv/Scripts/python.exe "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/validation_20261003/build_validation_design.py"
A second call re-derives the design and refuses if it differs from the frozen file.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CAMPAIGN = HERE.parent
sys.path.insert(0, str(CAMPAIGN))
import gp_campaign_6100 as camp  # noqa: E402  (imports the binding, the seed tools and the driver; runs nothing)

bnd, dsd, CODES = camp.bnd, camp.dsd, camp.CODES
LABEL = "gp_6100_validation_20261003"
H = 0.05                       # half-width of every finite-difference pair, in the unit cube of the mapped coordinates
ARMS = ("static", "evolving")
LEADING = ["calendar_loss_scale", "container_baseline", "cycle_exponent", "cycle_anchor_ratio"]
WEAK = ["degradation_price_ratio", "sigma_manufacturing_quality", "cycle_depth_slope", "eta_bol"]
N_CANDIDATES, K_NEIGHBOURS, PER_CLASS = 256, 8, 2
CLASSES = {"retired": "below 0.05", "transition": "0.25 to below 0.75", "operating": "at least 0.75"}   # mean recorded share operating of the neighbours
# The first rule for the operating class (above 0.95) found 1 candidate in 256, because the mean over eight neighbours in ten dimensions is
# smeared (largest value 0.958). It was changed to at least 0.75 on that count alone, before any location was chosen or anything frozen.
N_ENV_EXTRA = 4
SWEEP_U = [i / 8 for i in range(9)]
N_SWEEP_SOBOL = 3
D_COUNTS = {"plateau": 3, "edge_inside": 2, "edge_outside": 2}
E_COORDS = ["calendar_loss_scale", "degradation_price_ratio"]
E_ENV = 2
OVERLAP_TOL = 0.01
DESIGN_JSON = HERE / "VALIDATION_DESIGN.json"
DESIGN_CSV = HERE / "validation_design.csv"
# The seed tool declares six purposes; under the new label they are six new streams, used here as follows.
PURPOSE = {"A_candidates_sobol": "campaign_train_design", "C_settings_sobol": "campaign_holdout_design", "run_seeds": "campaign_fleet_seeds",
           "bootstrap": "campaign_bootstrap", "D_selection": "pilot_background_seeds"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rel(p: Path) -> str:
    return str(p.relative_to(CODES)).replace("\\", "/")


def main() -> int:
    from scipy.stats import qmc

    d = camp.load_design()
    box = json.loads((CODES / d["box_file"]).read_text(encoding="utf-8"))["coordinates"]
    names = d["coordinate_order"]
    fixed = dict(d["fixed_at_reference"])
    hi = names.index("num_discharge_hours")
    cont = [nm for nm in names if nm != "num_discharge_hours"]
    base, _ = bnd.load_verified_baseline()

    def unit_row(coords: dict) -> list[float]:
        return [float(camp.value_to_unit(box[nm], coords[nm])) for nm in names]

    def coords_from_u(u: list[float]) -> dict:
        c = {nm: camp.unit_to_value(box[nm], float(u[j])) for j, nm in enumerate(names)}
        c.update(fixed)
        return c

    # the simulator's records of the first block
    block = [p for p in d["points"] if p["role"] == "val" or p["index"] < d["first_block"]]
    rec = {}
    for arm in ARMS:
        rows = []
        for p in block:
            s = json.loads((CAMPAIGN / f"runs_{arm}" / f"summary_{arm}_{p['name']}.json").read_text(encoding="utf-8"))
            f = pd.read_csv(CAMPAIGN / f"runs_{arm}" / f"fleet_{arm}_{p['name']}.csv", float_precision="round_trip")
            rows.append({"name": p["name"], "role": p["role"], "frac_op": float(s["responses"]["frac_operating_at_horizon"]), "min_final_soh": float(f.final_soh.min())})
        rec[arm] = pd.DataFrame(rows).set_index("name")
    pts = {p["name"]: p for p in block}
    U_all = np.array([unit_row(p["coordinates"]) for p in block])
    tr_names = [p["name"] for p in block if p["role"] == "tr"]
    U_tr = np.array([unit_row(pts[n]["coordinates"]) for n in tr_names])
    frac_static_tr = rec["static"].loc[tr_names, "frac_op"].to_numpy(float)

    seeds_sobol_a = dsd.purpose_seeds(LABEL, PURPOSE["A_candidates_sobol"], 1)[0]
    seeds_sobol_c = dsd.purpose_seeds(LABEL, PURPOSE["C_settings_sobol"], 1)[0]
    n_loc = PER_CLASS * len(CLASSES)
    n_c = 1 + N_SWEEP_SOBOL
    run_seeds = dsd.purpose_seeds(LABEL, PURPOSE["run_seeds"], 2 * n_loc + N_ENV_EXTRA * n_loc + 2 * n_c)
    sel_seed = dsd.purpose_seeds(LABEL, PURPOSE["D_selection"], 1)[0]
    runs: list[dict] = []

    def add(name: str, blk: str, arm: str, group: str, role: str, coordinate: str | None, coords: dict, rs: int, fs: int, boot: int | None = None, extra: dict | None = None) -> None:
        r = {"name": f"{arm}_{name}", "block": blk, "arm": arm, "group": f"{arm}_{group}", "role": role, "coordinate": coordinate, "u": unit_row(coords),
             "coordinates": coords, "random_seed": int(rs), "fleet_seed": int(fs), "bootstrap_seed": boot}
        r.update(extra or {})
        runs.append(r)

    # ---- block A: locations
    S = qmc.Sobol(d=len(names), scramble=True, seed=seeds_sobol_a).random(N_CANDIDATES)
    cands = []
    for k in range(N_CANDIDATES):
        u = [float(H + (1 - 2 * H) * S[k, j]) for j in range(len(names))]
        u[hi] = min(int(S[k, hi] * 3), 2) / 2.0
        dist = np.sqrt(((U_tr - np.asarray(u)[None, :]) ** 2).sum(axis=1))
        nn = np.argsort(dist, kind="stable")[:K_NEIGHBOURS]
        m = float(frac_static_tr[nn].mean())
        cls = "retired" if m < 0.05 else "transition" if 0.25 <= m < 0.75 else "operating" if m >= 0.75 else None
        cands.append({"candidate": k, "u": u, "neighbour_mean_share_operating_static": m, "nearest_training_distance": float(dist.min()), "class": cls})
    chosen = []
    for c in CLASSES:
        chosen += [x for x in cands if x["class"] == c][:PER_CLASS]
    if len(chosen) != n_loc:
        ms = np.array([x["neighbour_mean_share_operating_static"] for x in cands])
        raise SystemExit(f"REFUSING: only {len(chosen)} of {n_loc} locations found among {N_CANDIDATES} candidates; class counts "
                         f"{ {c: sum(1 for x in cands if x['class'] == c) for c in CLASSES} }; neighbour-mean quantiles 0, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 1: "
                         f"{[round(float(np.quantile(ms, q)), 3) for q in (0, 0.25, 0.5, 0.75, 0.9, 0.95, 0.99, 1)]}")
    locations = []
    for li, x in enumerate(chosen):
        rs, fs = run_seeds[2 * li], run_seeds[2 * li + 1]
        env_extra = run_seeds[2 * n_loc + N_ENV_EXTRA * li: 2 * n_loc + N_ENV_EXTRA * (li + 1)]
        locations.append({"location": f"L{li}", **x, "random_seed": rs, "fleet_seed": fs, "further_environment_seeds": env_extra})
        u0 = x["u"]
        for arm in ARMS:
            g = f"A_L{li}"
            add(f"A_L{li}_centre", "A", arm, g, "centre", None, coords_from_u(u0), rs, fs)
            for nm in cont:
                j = names.index(nm)
                for tag, uu in (("minus", u0[j] - H), ("plus", u0[j] + H)):
                    u = list(u0); u[j] = uu
                    add(f"A_L{li}_{nm}_{tag}", "A", arm, g, tag, nm, coords_from_u(u), rs, fs)
            for lv in (0.0, 0.5, 1.0):
                if lv != u0[hi]:
                    u = list(u0); u[hi] = lv
                    add(f"A_L{li}_num_discharge_hours_level{int(lv * 2) + 2}", "A", arm, g, "level", "num_discharge_hours", coords_from_u(u), rs, fs)
            for e, es in enumerate(env_extra):
                add(f"B_L{li}_env{e + 1}", "B", arm, f"B_L{li}", "environment_replicate", None, coords_from_u(u0), es, fs, extra={"centre_run": f"{arm}_A_L{li}_centre"})
            for e, es in enumerate(env_extra[:E_ENV]):
                for nm in E_COORDS:
                    j = names.index(nm)
                    for tag, uu in (("minus", u0[j] - H), ("plus", u0[j] + H)):
                        u = list(u0); u[j] = uu
                        add(f"E_L{li}_env{e + 1}_{nm}_{tag}", "E", arm, f"E_L{li}_env{e + 1}", tag, nm, coords_from_u(u), es, fs, extra={"optional": True})

    # ---- block C: sweeps along the calendar-loss scale
    ci = names.index("calendar_loss_scale")
    ref_coords = {nm: box[nm]["reference"] for nm in names}
    SC = qmc.Sobol(d=len(names), scramble=True, seed=seeds_sobol_c).random(N_SWEEP_SOBOL)
    settings = [{"setting": "S0", "kind": "every other input at its reference value", "u_others": unit_row({**ref_coords, **fixed})}]
    for k in range(N_SWEEP_SOBOL):
        u = [float(SC[k, j]) for j in range(len(names))]
        u[hi] = min(int(SC[k, hi] * 3), 2) / 2.0
        settings.append({"setting": f"S{k + 1}", "kind": "other nine inputs from a new scrambled Sobol point", "u_others": u})
    for si, st in enumerate(settings):
        rs, fs = run_seeds[2 * n_loc + N_ENV_EXTRA * n_loc + 2 * si], run_seeds[2 * n_loc + N_ENV_EXTRA * n_loc + 2 * si + 1]
        st.update(random_seed=rs, fleet_seed=fs)
        for arm in ARMS:
            for k, uc in enumerate(SWEEP_U):
                if si == 0:
                    coords = {**ref_coords, **fixed}
                    coords["calendar_loss_scale"] = camp.unit_to_value(box["calendar_loss_scale"], uc)
                else:
                    u = list(st["u_others"]); u[ci] = uc
                    coords = coords_from_u(u)
                add(f"C_S{si}_cal{k}", "C", arm, f"C_S{si}", "sweep", "calendar_loss_scale", coords, rs, fs, extra={"sweep_index": k})

    # ---- block D (and R): pairs in the weak inputs around stored training settings chosen from each arm's fleet records
    rng = np.random.default_rng(sel_seed)
    d_sel: dict = {}
    for arm in ARMS:
        t = rec[arm].loc[tr_names]
        elig = {"plateau": sorted(t.index[(t.frac_op == 1.0) & (t.min_final_soh >= 0.82)]),
                "edge_inside": sorted(t.index[(t.frac_op == 1.0) & (t.min_final_soh < 0.805)]),
                "edge_outside": sorted(t.index[(t.frac_op >= 0.90) & (t.frac_op < 1.0)])}
        d_sel[arm] = {}
        for kind, n in D_COUNTS.items():
            pick = sorted(str(x) for x in rng.choice(elig[kind], size=n, replace=False))
            d_sel[arm][kind] = {"eligible": len(elig[kind]), "chosen": pick,
                                "record": {nm: {"share_operating": float(t.loc[nm, "frac_op"]), "lowest_final_soh": float(t.loc[nm, "min_final_soh"])} for nm in pick}}
            for nm in pick:
                p = pts[nm]
                for w in WEAK:
                    ui = float(camp.value_to_unit(box[w], p["coordinates"][w]))
                    a = min(max(ui - H, 0.0), 1.0 - 2 * H)
                    for tag, uu in (("a", a), ("b", a + 2 * H)):
                        coords = dict(p["coordinates"]); coords[w] = camp.unit_to_value(box[w], uu)
                        add(f"D_{kind}_{nm}_{w}_{tag}", "D", arm, f"D_{nm}", tag, w, coords, p["random_seed"], p["fleet_seed"],
                            extra={"region": kind, "stored_centre_run": f"{arm}_{nm}", "centre_u": ui})
        first = d_sel[arm]["plateau"]["chosen"][0]
        p = pts[first]
        add(f"R_{first}", "R", arm, f"R_{first}", "rerun", None, dict(p["coordinates"]), p["random_seed"], p["fleet_seed"], boot=int(p["bootstrap_seed"]),
            extra={"stored_run": f"{arm}_{first}", "stored_fleet_table": rel(CAMPAIGN / f"runs_{arm}" / f"fleet_{arm}_{first}.csv"),
                   "stored_fleet_table_sha256": sha(CAMPAIGN / f"runs_{arm}" / f"fleet_{arm}_{first}.csv")})

    # bootstrap seeds, one per run that has none (R keeps the stored run's)
    need = [r for r in runs if r["bootstrap_seed"] is None]
    for r, b in zip(need, dsd.purpose_seeds(LABEL, PURPOSE["bootstrap"], len(need))):
        r["bootstrap_seed"] = int(b)
    order = {"R": 0, "C": 1, "D": 2, "A": 3, "B": 4, "E": 5}
    runs.sort(key=lambda r: order[r["block"]])           # stable: reproduction first, then the reviewer's sweeps and pairs, then the stars

    # ---- gates
    gates: dict = {}
    names_seen = [r["name"] for r in runs]
    gates["run_names_distinct"] = len(set(names_seen)) == len(names_seen)
    fails, screen_fail, min_margin = [], [], float("inf")
    for r in runs:
        try:
            _, rep = bnd.map_settings(r["coordinates"], base, r["arm"], allow_proposed=True)
        except Exception as e:  # noqa: BLE001
            fails.append({"run": r["name"], "error": str(e)[:200]})
            continue
        min_margin = min(min_margin, rep["discharge_energy_screen"]["margin_kwh"])
        if not rep["discharge_energy_screen"]["passes"]:
            screen_fail.append(r["name"])
    gates["every_run_maps"] = not fails
    gates["mapping_failures"] = fails[:20]
    gates["static_discharge_screen_passes_everywhere"] = not screen_fail
    gates["min_screen_margin_kwh"] = min_margin
    new_seeds = [seeds_sobol_a, seeds_sobol_c, sel_seed] + list(run_seeds) + [r["bootstrap_seed"] for r in runs if r["block"] != "R"]
    gates["new_seeds_distinct"] = len(set(new_seeds)) == len(new_seeds)
    # the seed tool globs every *design*.csv under the companion folder, which would include this design's own table on a second call;
    # this folder's files are excluded by path (the campaign's own design.csv, one level up, stays in the comparison)
    old = {k: v for k, v in dsd.earlier_seeds().items() if Path(k).parts[:2] != (CAMPAIGN.name, HERE.name)}
    hits = {src: sorted(set(new_seeds) & s) for src, s in old.items() if set(new_seeds) & s}
    gates["new_seeds_new_against_earlier_designs"] = not hits
    gates["earlier_seed_check"] = {"new_seeds": len(new_seeds), "earlier_sources": len(old), "campaign_design_included": any(Path(k).parts == (CAMPAIGN.name, "design.csv") for k in old),
                                   "collisions": hits}
    # new locations (blocks A, B, C, E) must be distinct from every first-block setting; block D sits around stored training settings by
    # design, so its distance to them is recorded as a fact and is not a gate
    Uv = np.array([r["u"] for r in runs if r["block"] in ("A", "B", "C", "E")])
    dmin = np.sqrt(((Uv[:, None, :] - U_all[None, :, :]) ** 2).sum(axis=2)).min(axis=1)
    gates["min_distance_to_any_first_block_setting"] = float(dmin.min())
    gates["every_new_setting_distinct_from_training_and_holdout"] = bool(dmin.min() > OVERLAP_TOL)
    Ud = np.array([r["u"] for r in runs if r["block"] == "D"])
    gates["D_min_distance_to_any_first_block_setting (a fact, not a gate)"] = float(np.sqrt(((Ud[:, None, :] - U_all[None, :, :]) ** 2).sum(axis=2)).min())
    Uall_v = np.array([r["u"] for r in runs])
    gates["inside_the_box"] = bool((Uall_v >= -1e-12).all() and (Uall_v <= 1 + 1e-12).all())
    keys = ["run_names_distinct", "every_run_maps", "static_discharge_screen_passes_everywhere", "new_seeds_distinct", "new_seeds_new_against_earlier_designs",
            "every_new_setting_distinct_from_training_and_holdout", "inside_the_box"]
    gates["passes"] = all(gates[k] for k in keys)

    counts = {b: {arm: sum(1 for r in runs if r["block"] == b and r["arm"] == arm) for arm in ARMS} for b in order}
    design = {"status": "FROZEN" if gates["passes"] else "REFUSED", "label": LABEL, "written_by": "Sage 27 (Asus lane), STEVE_ASUS",
              "requests": "FROM-DELL17-821 and the reviewer's requirements in FROM-DELL17-822", "half_width_unit_cube": H,
              "campaign_design_sha256": sha(camp.DESIGN_JSON), "box_sha256": d["box_sha256"], "bundle": dict(bnd.EXPECTED), "coordinate_order": names,
              "fixed_at_reference": fixed, "fleet_size": d["fleet_size"], "simulation_years": d["simulation_years"], "leading_inputs": LEADING, "weak_inputs": WEAK,
              "seed_label": LABEL, "seed_purposes": PURPOSE, "sobol_seeds": {"A_candidates": seeds_sobol_a, "C_settings": seeds_sobol_c}, "D_selection_seed": sel_seed,
              "A_classification": {"rule": "mean recorded share operating at 25 years of the 8 nearest first-block static training settings (unit cube of the mapped coordinates)",
                                   "classes": CLASSES, "candidates": N_CANDIDATES, "class_counts_among_candidates": {c: sum(1 for x in cands if x["class"] == c) for c in CLASSES},
                                   "unclassified": sum(1 for x in cands if x["class"] is None)},
              "A_locations": locations, "C_settings": settings, "C_sweep_u": SWEEP_U, "D_selection": d_sel, "gates": gates,
              "run_counts": counts, "runs_core": sum(1 for r in runs if r["block"] != "E"), "runs_optional_E": sum(1 for r in runs if r["block"] == "E"), "runs": runs}
    if DESIGN_JSON.exists():
        old = json.loads(DESIGN_JSON.read_text(encoding="utf-8"))
        if old != json.loads(json.dumps(design)):
            raise SystemExit("REFUSING: a different validation design is already frozen here; move it aside by hand if that is intended")
        print("validation design re-derived and identical; sha256 " + sha(DESIGN_JSON)[:16])
        return 0
    if not gates["passes"]:
        (HERE / "VALIDATION_DESIGN_REFUSED.json").write_text(json.dumps(design, indent=1), encoding="utf-8")
        print(json.dumps({k: gates[k] for k in keys + ["mapping_failures", "min_distance_to_any_first_block_setting"]}, indent=1, default=str))
        raise SystemExit("REFUSING to freeze: a gate failed (see VALIDATION_DESIGN_REFUSED.json)")
    DESIGN_JSON.write_text(json.dumps(design, indent=1), encoding="utf-8")
    rows = []
    for r in runs:
        row = {k: r[k] for k in ("name", "block", "arm", "group", "role", "coordinate", "random_seed", "fleet_seed", "bootstrap_seed")}
        row.update({f"u_{nm}": r["u"][j] for j, nm in enumerate(names)})
        row.update(r["coordinates"])
        rows.append(row)
    pd.DataFrame(rows).to_csv(DESIGN_CSV, index=False, float_format="%.17g")
    print(json.dumps({"status": design["status"], "run_counts": counts, "runs_core": design["runs_core"], "runs_optional_E": design["runs_optional_E"],
                      "gates": {k: gates[k] for k in keys}, "min_screen_margin_kwh": min_margin, "min_distance_to_any_first_block_setting": gates["min_distance_to_any_first_block_setting"],
                      "A_class_counts": design["A_classification"]["class_counts_among_candidates"],
                      "A_locations": [(x["location"], x["class"], round(x["neighbour_mean_share_operating_static"], 3)) for x in locations],
                      "D_selection": {arm: {k: v["chosen"] for k, v in d_sel[arm].items()} for arm in ARMS}, "design_sha256": sha(DESIGN_JSON)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
