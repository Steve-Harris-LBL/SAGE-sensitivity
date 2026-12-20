"""Version 2 of the calendar-shape screen design. Writes a design file only; runs no fleet and edits no file of version 1.

Sensitivity 11 (Claude, DELL-17), 2026-10-03. See PROTOCOL_V2_ADDENDUM.md beside this file.

What it does:
  1. Rebuilds the 104 jobs with the first builder (build_design.build, imported unchanged) and requires them to equal the jobs of
     DESIGN_DRAFT.json, the draft the Asus verified at sha256 683b339b2b5899a0... .
  2. Adds the within-range yardstick: at each background and arm, the source shape with calendar_loss_scale multiplied by 0.8 and
     by 1.25, same seeds, omitted where the product leaves the ruled range read from the campaign's ruled box.
  3. Gives every job an owner, a result folder, a kind and a block, and writes DESIGN_V2.json with launch_ready true. The runner
     still refuses without an execution freeze that hashes this file.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import platform
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CAL = HERE.parent
ROOT = next(p for p in HERE.parents if (p / "_relay").is_dir())
PREP = ROOT / "SAGE/SAGE SENSITIVITY/sens_prep_6100_20260929_asus"
BOX = ROOT / "SAGE/SAGE SENSITIVITY/gp_6100_total_loss_20260929/BOX_6100_RULED.json"
DRAFT = CAL / "DESIGN_DRAFT.json"
DRAFT_SHA16 = "683b339b2b5899a0"
YARDSTICK_FACTORS = {"low": 0.8, "high": 1.25}
ADDED_FIELDS = ("owner", "result_directory", "kind", "block", "starts_only_after_asus_verification")
sys.path.insert(0, str(CAL))
import build_design as v1  # noqa: E402  (version 1 builder, imported only)
import calendar_coordinates as cc  # noqa: E402  (the adapter, imported only)


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rel(p: Path) -> str:
    return str(Path(p).relative_to(ROOT)).replace("\\", "/")


def build() -> dict:
    draft_sha = sha(DRAFT)
    if not draft_sha.startswith(DRAFT_SHA16):
        raise RuntimeError("DESIGN_DRAFT.json is not the draft the Asus verified")
    draft = json.loads(DRAFT.read_text(encoding="utf-8"))
    rebuilt = json.loads(json.dumps(v1.build()))
    if rebuilt["jobs"] != draft["jobs"] or rebuilt["backgrounds"] != draft["backgrounds"] or rebuilt["variants"] != draft["variants"]:
        raise RuntimeError("The first builder no longer reproduces the verified draft")

    sys.path.insert(0, str(PREP))
    from sens_driver_6100 import fixed_settings
    spec = importlib.util.spec_from_file_location("calendar_screen_binding_v2", PREP / "binding_6100.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    source, _ = b.load_verified_baseline()
    box = json.loads(BOX.read_text(encoding="utf-8"))
    if box.get("status") != "RULED" or not box["coordinates"]["calendar_loss_scale"]["ruled"]:
        raise RuntimeError("The calendar-loss scale range is not ruled")
    lo, hi = (float(x) for x in box["coordinates"]["calendar_loss_scale"]["bounds"])
    one = dict.fromkeys(cc.NAMES, 1.0)
    by_name = {j["run_name"]: j for j in draft["jobs"]}

    jobs = []
    for j in draft["jobs"]:
        jobs.append({**j, "owner": "DELL-17", "result_directory": "runs_" + j["arm"], "kind": "shape",
                     "block": j["background"] + ":" + j["arm"], "starts_only_after_asus_verification": False})
    yardstick, omitted = [], []
    for name, settings in draft["backgrounds"].items():
        for arm in ("static", "evolving"):
            centre = by_name[f"cal_{name}_{arm}_source_shape"]
            for side, factor in YARDSTICK_FACTORS.items():
                scale = float(settings["calendar_loss_scale"]) * factor
                if not (lo <= scale <= hi):
                    omitted.append({"background": name, "arm": arm, "side": side, "scale": scale, "ruled_range": [lo, hi]})
                    continue
                st = {**settings, "calendar_loss_scale": scale}
                operating, mapping = b.map_settings(st, source, arm, allow_proposed=True)
                if not mapping["discharge_energy_screen"]["passes"]:
                    raise RuntimeError("Discharge energy screen fails for a yardstick job")
                overrides = {**operating, **cc.to_overrides(one, source),
                             **fixed_settings(100, 25, v1.seed(name + ":environment"), v1.seed(name + ":modules"))}
                differs = sorted(k for k in set(overrides) | set(centre["overrides"]) if overrides.get(k) != centre["overrides"].get(k))
                if differs != ["calendar_loss_scale"]:
                    raise RuntimeError("A yardstick job differs from its centre in more than the scale: " + repr(differs))
                if overrides["calendar_loss_scale"] != scale:
                    raise RuntimeError("The scale did not reach the overrides")
                yardstick.append({"run_name": f"cal_{name}_{arm}_amplitude_{side}", "background": name, "arm": arm,
                                  "variant": "amplitude_" + side, "coordinates": {**st, **one}, "overrides": overrides,
                                  "bootstrap_seed": centre["bootstrap_seed"], "mapping_report": mapping,
                                  "purpose": "calendar_shape_screen", "label": "TRANSFER_SCENARIO_SCREEN_NOT_SOURCE_UNCERTAINTY",
                                  "owner": "DELL-17", "result_directory": "runs_" + arm, "kind": "yardstick",
                                  "block": name + ":" + arm, "starts_only_after_asus_verification": True,
                                  "yardstick_factor": factor, "yardstick_side": side})
    jobs += yardstick
    names = [j["run_name"] for j in jobs]
    if len(jobs) != 116 or len(set(names)) != 116 or len(yardstick) != 12 or len(omitted) != 4:
        raise RuntimeError(f"Unexpected counts: {len(jobs)} jobs, {len(yardstick)} yardstick, {len(omitted)} omitted")
    for j in jobs[:104]:
        if {k: v for k, v in j.items() if k not in ADDED_FIELDS} != by_name[j["run_name"]]:
            raise RuntimeError("An original job changed: " + j["run_name"])
    for bg in draft["backgrounds"]:
        pairs = {(j["overrides"]["random_seed"], j["overrides"]["fleet_seed"]) for j in jobs if j["background"] == bg}
        if len(pairs) != 1:
            raise RuntimeError("More than one seed pair in background " + bg)

    return {"status": "VERSION_2_FOR_EXECUTION_FREEZE", "version": 2, "user_authorized": True, "launch_ready": True,
            "written": time.strftime("%Y-%m-%d %H:%M:%S"), "machine": platform.node(), "written_by": "Sensitivity 11 (Claude), DELL-17",
            "machine_allocation": "Every job owned by DELL-17 at the freeze; an unstarted job may move to STEVE_ASUS only by a written allocation amendment (PROTOCOL_V2_ADDENDUM.md section 5)",
            "bundle": draft["bundle"], "bundle_sha256": draft["bundle_sha256"],
            "adapter_sha256": sha(CAL / "calendar_coordinates.py"), "protocol_sha256": sha(CAL / "PROTOCOL.md"),
            "addendum_sha256": sha(HERE / "PROTOCOL_V2_ADDENDUM.md"), "ruled_box": rel(BOX), "ruled_box_sha256": sha(BOX),
            "first_builder_sha256": sha(CAL / "build_design.py"), "this_builder_sha256": sha(Path(__file__).resolve()),
            "draft_design": rel(DRAFT), "draft_design_sha256": draft_sha,
            "draft_jobs_carried_unchanged": 104, "fields_added_to_every_job": list(ADDED_FIELDS),
            "backgrounds": draft["backgrounds"], "variants": draft["variants"],
            "yardstick": {"factors": YARDSTICK_FACTORS, "coordinate": "calendar_loss_scale", "ruled_range": [lo, hi],
                          "jobs": len(yardstick), "sides_omitted_because_outside_the_ruled_range": omitted,
                          "comparison": "each shape coordinate's change from the source shape against the scale's change on the same side, same background and arm"},
            "jobs": jobs, "execution_order": names, "production_fleets": len(jobs), "modules_per_fleet": 100,
            "tolerances_are_in": "score_screen.py (TOLERANCES), unchanged in version 2"}


if __name__ == "__main__":
    out = build()
    target = HERE / "DESIGN_V2.json"
    if target.exists():
        old = json.loads(target.read_text(encoding="utf-8"))
        same = all(old[k] == json.loads(json.dumps(out))[k] for k in out if k not in ("written",))
        if not same:
            raise SystemExit("REFUSING: DESIGN_V2.json exists and differs; a changed design needs a new version, not an overwrite")
        print(json.dumps({"unchanged": True, "sha256": sha(target)}))
    else:
        target.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"written": str(target), "sha256": sha(target), "jobs": out["production_fleets"],
                          "yardstick_jobs": out["yardstick"]["jobs"], "omitted": out["yardstick"]["sides_omitted_because_outside_the_ruled_range"]}, indent=1))
