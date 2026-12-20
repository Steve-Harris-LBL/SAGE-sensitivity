"""Second read, part 2 (Sage 27, STEVE_ASUS). Read only.

 1. DELL-17's 41 registry rows (registry_rows_pen_refit_20261004.json) against the facts derived here from the refit archive's records.
 2. A facts sheet (refit and original, rounded for reading) and the replacement texts, written to files beside this script so that the
    numbers in the new wording can be read against the records by a reader.

Run (from Codes):  _env/dv/Scripts/python.exe "<this file>"
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import second_read_facts as srf

HERE = Path(__file__).resolve().parent
PEN = srf.PEN
RESP_ID = {"rmst": "rmst", "p05": "p05", "frac_op": "frac_op", "sd": "sd", "logR": "logR", "logRPSY": "logRPSY"}


def fact_for(rid: str, mine: dict) -> tuple[str, object] | None:
    """The derived fact a registry id names, or None if the row is not one of the quoted quantities."""
    core = rid.removeprefix("pen_refit_").removesuffix("_20261004")
    m = re.fullmatch(r"(holdout_error|holdout_inside|cv_error|signal_variance)_(\w+?)_(static|evolving)", core)
    if m:
        stem = {"holdout_error": "holdout_error", "holdout_inside": "holdout_inside_of_60", "cv_error": "cv_error", "signal_variance": "signal"}[m.group(1)]
        k = f"{stem} {m.group(3)} {m.group(2)}"
        return k, mine[k]
    m = re.fullmatch(r"above_25_rmst_(static|evolving)", core)
    if m:
        k = f"above_upper {m.group(1)} rmst"
        return k, mine[k]
    m = re.fullmatch(r"outside_unit_frac_op_(static|evolving)", core)
    if m:
        k = f"outside_physical {m.group(1)} frac_op"
        return k, mine[k]
    m = re.fullmatch(r"duration_share_positive_(static|evolving)", core)
    if m:
        k = f"duration_share_positive_2_to_4 {m.group(1)}"
        return k, mine[k]
    m = re.fullmatch(r"weak4_(A|B)_(low|high)_(static|evolving)", core)
    if m:
        k = f"weak4 {m.group(3)} {m.group(1)} range"
        return k + f" [{m.group(2)}]", mine[k][0 if m.group(2) == "low" else 1]
    m = re.fullmatch(r"weak4_A_(low|high)_both", core)
    if m:
        return f"weak4 A range both arms [{m.group(1)}]", mine["weak4 A range both arms"][0 if m.group(1) == "low" else 1]
    m = re.fullmatch(r"price_(A|B)_(static|evolving)", core)
    if m:
        k = f"{m.group(1)} {m.group(2)} rmst degradation_price_ratio"
        return k, mine[k]
    m = re.fullmatch(r"frac_op_calendar_A_(static|evolving)", core)
    if m:
        k = f"A {m.group(1)} frac_op calendar_loss_scale"
        return k, mine[k]
    m = re.fullmatch(r"A_over_B_efficiency_(static|evolving)", core)
    if m:
        k = f"A_over_B efficiency {m.group(1)}"
        return k, mine[k]
    if core == "starts_at_iteration_limit_final_models":
        return core, mine[core]
    m = re.fullmatch(r"length_scale_at_bound_(\w+)", core)
    if m:
        k = f"models with {m.group(1)} length scale at upper bound"
        return k, mine[k]
    return None


def g(x: object, n: int = 4) -> str:
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return str(x)
    if isinstance(x, int):
        return str(x)
    if isinstance(x, float):
        return f"{x:.{n}g}"
    if isinstance(x, list):
        return "[" + ", ".join(g(v, n) for v in x) + "]"
    return str(x)


def sheet(mine: dict, extra: dict, label: str) -> str:
    L = [f"FACTS SHEET, {label} (derived on STEVE_ASUS from the archive's own records)"]
    L.append("per model: holdout error | inside of 60 | CV error | outside physical (above, below) | kept iterations | iterations of the three starts | maxiter | "
             "loglik gap best two | best to worst | signal | signal at upper | length scales at upper")
    for arm in srf.ARMS:
        for r in srf.RESP:
            k = f"{arm} {r}"
            L.append(f"  {k:17s} {g(mine['holdout_error ' + k])} | {mine['holdout_inside_of_60 ' + k]} | {g(mine['cv_error ' + k])} | {mine['outside_physical ' + k]} "
                     f"({mine['above_upper ' + k]}, {mine['below_zero ' + k]}) | {mine['kept_iterations ' + k]} | {mine['iterations_all_starts ' + k]} | {mine['maxiter ' + k]} | "
                     f"{g(mine['loglik_gap_best_two ' + k], 3)} | {g(mine['loglik_gap_best_worst ' + k], 4)} | {g(mine['signal ' + k], 5)} | {mine['signal_at_upper ' + k]} | "
                     f"{mine['length_scales_at_upper ' + k]} | msg {mine['kept_message ' + k][:38]}")
    for arm in srf.ARMS:
        for r in srf.EFFECT_RESP:
            L.append(f"  effects {arm} {r}: input | A (expected absolute effect) | point rank [interval] | B (effect of the posterior mean) | A/B")
            order = sorted(srf.INPUTS, key=lambda k: mine[f"rank {arm} {r} {k}"][0])
            for k in order:
                a, b, rk = mine[f"A {arm} {r} {k}"], mine[f"B {arm} {r} {k}"], mine[f"rank {arm} {r} {k}"]
                L.append(f"    {k:28s} {g(a, 5):>10s} | {g(rk[0])} [{g(rk[1])}, {g(rk[2])}] | {g(b, 5):>10s} | {g(a / b, 4)}")
        L.append(f"  duration {arm}: share positive {g(mine['duration_share_positive_2_to_4 ' + arm], 5)}, mean signed {g(mine['duration_mean_signed_2_to_4 ' + arm], 5)}")
        L.append(f"  weak4 {arm}: {mine['weak4 ' + arm + ' names']} A range {g(mine['weak4 ' + arm + ' A range'], 5)} B range {g(mine['weak4 ' + arm + ' B range'], 5)}")
        L.append(f"  A over B {arm}: calendar {g(mine['A_over_B calendar ' + arm], 5)}, efficiency {g(mine['A_over_B efficiency ' + arm], 5)}")
        for k in srf.LEAD5:
            L.append(f"  signed {arm} rmst {k}: derivative mean signed {g(extra['mean_signed_derivative_per_range ' + arm + ' rmst ' + k], 5)}, "
                     f"share of full-range contrasts positive {g(extra['share_positive_full_range_contrast ' + arm + ' rmst ' + k], 4)}")
    L.append(f"  starts: {mine['starts_at_iteration_limit_final_models']} of {mine['starts_total_final_models']} at the iteration limit (final models)")
    for name in ("cycle_depth_slope", "degradation_price_ratio", "eta_bol"):
        L.append(f"  models with {name} length scale at upper bound: {mine['models with ' + name + ' length scale at upper bound']} of 12")
    L.append(f"  models with signal at upper bound: {mine['models with signal at upper bound']}")
    L.append(f"  weak4 A range both arms: {g(mine['weak4 A range both arms'], 5)}")
    return "\n".join(L) + "\n"


def main() -> int:
    mine, extra = {}, {}
    for col, arch in srf.ARCHIVE.items():
        mine[col], extra[col] = srf.derive(arch)
    rows = json.loads((PEN / "registry_rows_pen_refit_20261004.json").read_text(encoding="utf-8"))
    res, unmapped, bad = [], [], []
    for r in rows:
        f = fact_for(r["id"], mine["refit"])
        if f is None:
            unmapped.append(r["id"])
            continue
        ok, rel = srf.same(float(r["value"]) if not isinstance(f[1], (list, str)) else r["value"], f[1])
        res.append({"id": r["id"], "registered": r["value"], "fact": f[0], "derived_here": f[1], "agrees": ok, "relative_difference": rel})
        if not ok:
            bad.append(r["id"])
    rep = {"written": time.strftime("%Y-%m-%d %H:%M:%S"), "rows": len(rows), "mapped_to_a_derived_fact": len(res), "agree": sum(1 for x in res if x["agrees"]), "disagree": bad,
           "not_one_of_the_quoted_quantities (not checked here)": unmapped, "largest_relative_difference": max(x["relative_difference"] for x in res), "detail": res}
    (HERE / "SECOND_READ_REGISTRY_ROWS.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in rep.items() if k != "detail"}, indent=1))
    (HERE / "facts_sheet_refit.txt").write_text(sheet(mine["refit"], extra["refit"], "STRICT REFIT first_block_refit_tight_20261003_171442"), encoding="utf-8")
    (HERE / "facts_sheet_original.txt").write_text(sheet(mine["original"], extra["original"], "REGISTERED FIT first_block_20261003_094347"), encoding="utf-8")
    out = []
    for f in ("items_main.json", "items_si.json", "items_si_2.json"):
        for i, it in enumerate(json.loads((PEN / f).read_text(encoding="utf-8"))):
            out.append(f"##### {f} item {i}\nWHY: {it.get('why')}\nOLD PREFIX: {it.get('old_prefix')}\nNEW: {it.get('new')}\n")
    (HERE / "replacement_texts_for_reading.txt").write_text("\n".join(out), encoding="utf-8")
    print("sheets and texts written;", len(out), "items")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
