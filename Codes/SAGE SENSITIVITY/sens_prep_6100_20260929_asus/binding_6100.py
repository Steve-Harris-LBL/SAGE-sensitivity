"""Read-only binding and parameter mapping for the 6,100 kWh / total-loss-charge SAGE reference (Asus, 2026-09-29).

A separately versioned successor of the sensitivity lane's _ops/production_contract_20260929/baseline_binding.py, which binds the
7,055 kWh reference and stays that record (FROM-DELL17-810). Same structure and refusals; what differs:
  - the bundle is SAGE_production_6100kWh_total_loss_20260929/asus_run2/calibration/calibrated_baseline, bound by its certificate,
    its launch gate, the second run's clearance and the known-answer control of its calibration driver;
  - the repository root is found by walking up to the folder that holds _relay and _env, so the move of the companion folder under
    SAGE/SAGE SENSITIVITY/ cannot misplace it;
  - two mappings beyond the direct ones, both labelled PROPOSED until the sensitivity lane and Steve rule them:
      eta_bol  the efficiency co-set on FIXED hardware: both beginning-of-life efficiencies set to v, both end-of-life efficiencies
               to v minus the source drop at the 0.80 threshold (0.05 x 0.2 / 0.3), the thermal rise rescaled with the heat fraction
               exactly as the old co-set did, and capacity_kwh NOT changed;
      cycling  the four scenario coordinates of _ops/cycling_scenarios_20260928/cycling_coordinates.py (unchanged, hash-pinned),
               whose cycle_loss_scale output multiplies BOTH cycling components in the complete model (break-in as well as long-term),
               which the mapping reports rather than hides;
  - the static discharge-energy screen is evaluated on the loaded bundle and RETURNS its verdict and margin instead of raising, so
    a design can see which points violate it; the old refusal is kept as check_discharge_capacity for callers that want it.
No simulator, canonical SAGE parameter file, GP or campaign driver is imported.
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path


def find_codes_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "_relay").is_dir() and (p / "_env").is_dir():
            return p
    raise FileNotFoundError("repository root (holding _relay and _env) not found above " + str(start))


HERE = Path(__file__).resolve().parent
CODES = find_codes_root(HERE)
CAMPAIGN = CODES / "SAGE_production_6100kWh_total_loss_20260929"
CALIBRATION = CAMPAIGN / "asus_run2" / "calibration"
BUNDLE = CALIBRATION / "calibrated_baseline"
EXPECTED = {
    "SAGE.ipynb": "433ee151d1ef1c3e3b802e6f7594f4e8100e3344f1d3f34d9db377591b41ec61",
    "sage_params.csv": "3dab9e4ea34f92ca0f34e41aa4ddc1e801581c54f770d938afbbb115d67ad660",
    "parameter_provenance.csv": "bdd42c9cf0c67d19130ce3fa1ba877dc07ec80d1dd95898c91c8574ae857dc5e",
    "check_provenance.py": "d2e1b9b55358d72271637dae655e6885b7496f6239fa9d589510b2897c93ca7c",
}
CERTIFICATE_KEYS = {"SAGE.ipynb": "notebook_sha256", "sage_params.csv": "calibrated_parameter_sha256",
                    "parameter_provenance.csv": "calibrated_provenance_sha256", "check_provenance.py": "provenance_checker_sha256"}
INACTIVE = {"calendar_fade_at_horizon": 0.0, "calendar_anchor_horizon_years": 1.0, "beta_cal": 1.0, "alpha_cal": 0.0, "E_a_cal": 0.0,
            "t_formation_hours": 0.0, "SoC_ref": 0.5, "k_cyc": 0.0, "beta_cyc": 1.0, "E_a_cyc": 0.0}
DIRECT = {"container_baseline", "vertical_temp_gradient_C", "num_discharge_hours", "sigma_manufacturing_quality",
          "degradation_price_usd_per_unit_fade", "calendar_loss_scale", "cycle_loss_scale"}
CYCLING = ("cycle_anchor_ratio", "cycle_exponent", "cycle_depth_slope", "cycle_rate_slope")
PROPOSED = {"eta_bol"} | set(CYCLING)
ARMS = {"static": "legacy", "evolving": "basis"}
CYC_ADAPTER = CODES / "SAGE" / "SAGE SENSITIVITY" / "_ops" / "cycling_scenarios_20260928" / "cycling_coordinates.py"
CYC_ADAPTER_SHA = "41d3e8343d578834c471c32de4c2a9634fc239066d2bdce335e9f3d10f9554ba"   # as pinned by the old pilot design (adapter_sha256)
SOURCE_EFFICIENCY_DROP_PER_UNIT_FADE = 0.05 / 0.30          # the source relationship: 0.95 at SoH 1, 0.90 at SoH 0.70


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def read_parameters(path: Path) -> dict:
    params: dict = {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name, kind = row["name"], row["dtype"]
            require(name not in params, "Duplicate parameter: " + name)
            if kind in ("float", "int"):
                value = float(row["value_float"])
                require(math.isfinite(value), "Nonfinite parameter: " + name)
                if kind == "int":
                    require(value.is_integer(), "Noninteger parameter: " + name)
                    value = int(value)
            elif kind == "str":
                value = row["value_str"]
            elif kind == "bool":
                token = row["value_bool"].strip().lower()
                require(token in ("true", "false", "1", "0"), "Invalid boolean: " + name)
                value = token in ("true", "1")
            elif kind == "list":
                value = [float(x.strip()) for x in row["value_list"].split(",") if x.strip()]
            else:
                raise ValueError("Unsupported CSV type: " + kind)
            params[name] = value
    return params


def load_verified_baseline() -> tuple[dict, dict]:
    certificate = read_json(CALIBRATION / "calibration.json")
    observed = {name: digest(BUNDLE / name) for name in EXPECTED}
    require(observed == EXPECTED, "Calibrated 6,100 kWh bundle differs from its recorded identities")
    require(all(certificate[CERTIFICATE_KEYS[k]] == v for k, v in EXPECTED.items()), "Calibration certificate does not bind the identities")
    require(digest(BUNDLE / "calibration.json") == digest(CALIBRATION / "calibration.json"), "Calibration certificate copies differ")
    clearance = read_json(CAMPAIGN / "RUN_CLEARANCE_RUN2.json")
    gate = read_json(CALIBRATION / "LAUNCH_GATE.json")
    control = read_json(CAMPAIGN / "verification" / "CONTROL_DRIVER.json")
    require(clearance["cleared"] and gate["pass"] and control["held"], "Readiness evidence of the 6,100 kWh campaign is not passing")
    require(gate["source_clearance_sha256"] == digest(CAMPAIGN / "RUN_CLEARANCE_RUN2.json"), "Launch gate clearance identity differs")
    require(gate["calibration_report_sha256"] == digest(CALIBRATION / "calibration.json"), "Launch gate calibration identity differs")
    require(certificate["converged"], "Calibration did not meet its tolerance")
    last = certificate["iterations"][-1]
    require(last["relative_residual"] <= certificate["relative_tolerance"], "Accepted residual fails its declared tolerance")
    require(gate["reference_retired"] and gate["reference_hold_exercised"] and not last["reference_right_censored"], "Reference retirement/hold gate fails")
    base = read_parameters(BUNDLE / "sage_params.csv")
    require(base["container_baseline"] == 25 and base["SoH_EOL"] == 0.8, "Wrong temperature or service threshold")
    require(base["capacity_kwh"] == 6100 and base["simulation_years"] == 25, "Wrong reference hardware or horizon")
    require(base["calendar_model"] == base["cycle_model"] == "gasper2022", "Wrong source model")
    require(base["charge_scheduler"] == "degradation_aware", "Wrong reference scheduler")
    require(all(base[k] == v for k, v in INACTIVE.items()), "Inactive sentinels differ")
    require(base["degradation_price_usd_per_unit_fade"] == last["input_price"], "Saved price is not the accepted evaluated input")
    for key, expected in {"eta_charge_eol": 0.9166666666666666, "eta_discharge_eol": 0.9166666666666666,
                          "lli_plateau_drop_v_at_eol": 0.03333333333333332, "resistance_growth_frac_at_eol": 0.1466666666666666}.items():
        require(math.isclose(base[key], expected, rel_tol=1e-12, abs_tol=1e-15), "Missing retirement co-setting: " + key)
    return base, certificate


def discharge_energy_screen(params: dict) -> dict:
    """The static retirement energy inequality on the given parameters (NOT a scheduler feasibility test): energy the module can
    deliver at the meter in one discharge at service retirement against the block's obligation."""
    hours = params["num_discharge_hours"]
    available = params["capacity_kwh"] * params["SoH_EOL"] * (params["SoC_max_EOL"] - params["SoC_min_EOL"]) * params["eta_discharge_eol"]
    need = hours * params["P_dis"]
    return {"available_kwh_at_retirement": available, "obligation_kwh": need, "margin_kwh": available - need, "passes": need <= available + 1e-9}


def check_discharge_capacity(params: dict) -> None:
    require(params["num_discharge_hours"] in (2, 3, 4), "Duration must be one of the declared 2, 3, 4 hour levels")
    require(discharge_energy_screen(params)["passes"], "Meter discharge requirement exceeds retained energy at service retirement")


def eta_bol_min_for_four_hours(base: dict) -> float:
    """Smallest beginning-of-life efficiency for which the fixed-hardware co-set still passes the four-hour static screen."""
    drop = SOURCE_EFFICIENCY_DROP_PER_UNIT_FADE * (1.0 - base["SoH_EOL"])
    eta_eol_min = 4 * base["P_dis"] / (base["capacity_kwh"] * base["SoH_EOL"] * (base["SoC_max_EOL"] - base["SoC_min_EOL"]))
    return eta_eol_min + drop


def eta_coset(v: float, base: dict) -> dict:
    """PROPOSED fixed-hardware efficiency co-set (unruled)."""
    require(0.5 < v <= 1.0, "eta_bol out of range")
    drop = SOURCE_EFFICIENCY_DROP_PER_UNIT_FADE * (1.0 - base["SoH_EOL"])
    ref_eol = base["eta_discharge_bol"] - drop
    require(math.isclose(ref_eol, base["eta_discharge_eol"], rel_tol=0, abs_tol=1e-12), "The bundle's efficiency endpoints do not follow the source relationship")
    rise = base["calibrated_temp_rise_rated"] * (1.0 / v - 1.0) / (1.0 / base["eta_discharge_bol"] - 1.0)
    return {"eta_charge_bol": v, "eta_discharge_bol": v, "eta_charge_eol": v - drop, "eta_discharge_eol": v - drop, "calibrated_temp_rise_rated": rise}


_cyc = None


def cycling_adapter():
    global _cyc
    if _cyc is None:
        require(digest(CYC_ADAPTER) == CYC_ADAPTER_SHA, "The cycling-scenario adapter differs from the pinned version")
        spec = importlib.util.spec_from_file_location("cycling_coordinates", CYC_ADAPTER)
        _cyc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_cyc)
    return _cyc


def cycling_overrides(coords: dict, base: dict) -> dict:
    cyc = cycling_adapter()
    src = {k: float(base[k]) for k in ("gasper_a0", "gasper_a1", "gasper_a2", "gasper_beta", "cycle_loss_scale")}
    o = cyc.to_overrides({k: float(coords[k]) for k in CYCLING}, src, enforce_bounds=False)
    cyc.assert_screen(o)
    return o


def cycling_reference(base: dict) -> dict:
    """The four scenario coordinates at which the adapter returns the bundle's own source scalars."""
    return {"cycle_anchor_ratio": 1.0, "cycle_exponent": float(base["gasper_beta"]), "cycle_depth_slope": 1.0, "cycle_rate_slope": 1.0}


def map_settings(settings: dict, base: dict, arm: str = "static", allow_proposed: bool = False) -> tuple[dict, dict]:
    """Coordinates -> production overrides, plus a report (screen verdict, which cycling components the mapping touches).
    Direct coordinates always; PROPOSED coordinates (eta_bol, the cycling scenarios) only with allow_proposed=True."""
    require(arm in ARMS, "Unknown price arm")
    unknown = set(settings) - DIRECT - PROPOSED - {"degradation_price_ratio"}
    require(not unknown, "Unreviewed or inactive coordinate: " + ", ".join(sorted(unknown)))
    require(not (set(INACTIVE) & set(settings)), "Inactive legacy coordinate")
    require(not {"degradation_price_ratio", "degradation_price_usd_per_unit_fade"} <= set(settings), "Specify price or price ratio, not both")
    proposed = sorted(PROPOSED & set(settings))
    require(allow_proposed or not proposed, "Proposed mappings used without allow_proposed: " + ", ".join(proposed))
    cyc_given = [k for k in CYCLING if k in settings]
    require(not cyc_given or len(cyc_given) == len(CYCLING), "The cycling scenario needs all four coordinates or none")
    require(not (cyc_given and "cycle_loss_scale" in settings), "cycle_loss_scale is derived by the cycling scenario; do not set both")
    overrides: dict = {"price_model": ARMS[arm]}
    report: dict = {"proposed_mappings_used": proposed}
    for key, value in settings.items():
        if key in CYCLING:
            continue
        require(not isinstance(value, bool), "Boolean is not a numeric coordinate")
        v = float(value)
        require(math.isfinite(v), "Nonfinite coordinate: " + key)
        if key == "degradation_price_ratio":
            require(v > 0, "Price ratio must be positive")
            overrides["degradation_price_usd_per_unit_fade"] = v * base["degradation_price_usd_per_unit_fade"]
        elif key == "num_discharge_hours":
            require(v.is_integer() and int(v) in (2, 3, 4), "Duration must be 2, 3 or 4 h; never silently rounded")
            overrides[key] = int(v)
        elif key == "eta_bol":
            overrides.update(eta_coset(v, base))
        else:
            if key in ("calendar_loss_scale", "cycle_loss_scale", "sigma_manufacturing_quality", "vertical_temp_gradient_C", "degradation_price_usd_per_unit_fade"):
                require(v >= 0, "Negative coordinate: " + key)
            overrides[key] = v
    if cyc_given:
        o = cycling_overrides(settings, base)
        overrides.update(o)
        report["cycling_scalars"] = o
        report["cycle_loss_scale_also_scales_breakin"] = abs(o["cycle_loss_scale"] - float(base["cycle_loss_scale"])) > 0
    screen = discharge_energy_screen({**base, **overrides})
    report["discharge_energy_screen"] = screen
    require(all(math.isfinite(v) for v in overrides.values() if isinstance(v, (float, int)) and not isinstance(v, bool)), "Mapped override is nonfinite")
    return overrides, report


def build_contract() -> dict:
    base, certificate = load_verified_baseline()
    ref, rep = map_settings({}, base)
    require(all(base[k] == v for k, v in ref.items()), "Reference mapping changes the baseline")
    cyc_ref, cyc_rep = map_settings(cycling_reference(base), base, allow_proposed=True)
    cyc_exact = {k: (cyc_ref[k], base[k]) for k in ("gasper_a0", "gasper_a1", "gasper_a2", "gasper_beta", "cycle_loss_scale")}
    eta_ref, _ = map_settings({"eta_bol": base["eta_discharge_bol"]}, base, allow_proposed=True)
    return {"status": "BINDING_6100_PREPARATION_ONLY", "execution_authorized": False, "bundle_relative_path": str(BUNDLE.relative_to(CODES)).replace("\\", "/"),
            "bundle_sha256": EXPECTED, "calibration_report_sha256": digest(CALIBRATION / "calibration.json"), "binding_script_sha256": digest(Path(__file__)),
            "codes_root_found": str(CODES), "price_definition": certificate["definition"], "accepted_by": certificate.get("accepted_by"),
            "reference_price": base["degradation_price_usd_per_unit_fade"], "reference_residual": certificate["iterations"][-1]["relative_residual"],
            "reference_mapping_exact": True, "reference_discharge_energy_screen": rep["discharge_energy_screen"],
            "cycling_reference_reproduces_source_scalars": {k: {"mapped": a, "bundle": b, "abs_diff": abs(a - b)} for k, (a, b) in cyc_exact.items()},
            "eta_coset_at_reference_changes": {k: (eta_ref[k], base[k]) for k in eta_ref if k != "price_model" and eta_ref[k] != base[k]},
            "eta_bol_min_for_four_hours_fixed_hardware": eta_bol_min_for_four_hours(base),
            "reference_parameters": {k: base[k] for k in sorted(DIRECT | set(INACTIVE) | {"capacity_kwh", "SoH_EOL", "P_dis", "P_ch", "simulation_years", "eta_charge_bol",
                                                                                          "eta_discharge_bol", "eta_charge_eol", "eta_discharge_eol", "calibrated_temp_rise_rated",
                                                                                          "gasper_a0", "gasper_a1", "gasper_a2", "gasper_beta", "gasper_breakin_efc_per_day"})}}


if __name__ == "__main__":
    out = HERE / "BINDING_6100.json"
    report = build_contract()
    out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "reference_price", "reference_residual", "eta_bol_min_for_four_hours_fixed_hardware",
                                             "reference_discharge_energy_screen", "cycling_reference_reproduces_source_scalars", "eta_coset_at_reference_changes")}, indent=1, default=str))
