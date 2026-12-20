"""DELL-17 second reading of the Lawrencium merge (lawrencium/PLAN_LAWRENCIUM.md P-LR-4 to P-LR-6), from the synced files only.
Sensitivity 16, DELL-17, 2026-12-16. Run from Codes:
  _env/dv/Scripts/python.exe "SAGE sensitivity/gp_6100_open_evening_20261215/dell_checks/second_reader_lr_merge_20261216.py" MERGE_LOG_NAME
Writes dell_checks/lr_merge_20261216/SECOND_READER.json. Reads only; changes nothing in the package.
"""
import hashlib, json, sys
from datetime import datetime
from pathlib import Path
import pandas as pd

PKG = Path("SAGE sensitivity/gp_6100_open_evening_20261215")
LR = PKG / "lawrencium"
RET = LR / "returned" / "lr_out"
OUT = PKG / "dell_checks" / "lr_merge_20261216"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

mlog = json.loads((LR / sys.argv[1]).read_text(encoding="utf-8"))
L = json.loads((LR / "LR_JOBS.json").read_text(encoding="utf-8"))
# Run names repeat across the four collapse regions (3 names x 4 folders), so fleets are keyed by their index in LR_JOBS main, never by name.
res = {}
for f in (RET / "results").glob("main_*.json"):
    r = json.loads(f.read_text(encoding="utf-8"))
    assert r["run_name"] == L["main"][r["lr_index"]]["run_name"], f.name
    res[r["lr_index"]] = r
merged = mlog["merged"]
mset = set(merged)
merged_idx = [i for i, j in enumerate(L["main"]) if j["run_name"] in mset]

# 1. every merged fleet's files in the package equal the returned copies, and its Lawrencium result was OK
mism, missing, notok, notmain = [], [], [], []
notmain = sorted(mset - {j["run_name"] for j in L["main"]})
for i in merged_idx:
    j = L["main"][i]; run = j["run_name"]
    if res.get(i, {}).get("status") != "OK":
        notok.append(f"{j['out']}/{run}")
    src, dst = RET / j["out"], PKG / j["out"]
    for name in (f"summary_{run}.json", f"fleet_{run}.csv", f"env_{run}.json", f"schedule_{run}.npz"):
        if not (dst / name).exists():
            missing.append(f"{j['out']}/{name}")
        elif sha(src / name) != sha(dst / name):
            mism.append(f"{j['out']}/{name}")
    a = sorted(p.relative_to(src / f"run_{run}").as_posix() for p in (src / f"run_{run}").rglob("*") if p.is_file())
    b = sorted(p.relative_to(dst / f"run_{run}").as_posix() for p in (dst / f"run_{run}").rglob("*") if p.is_file()) if (dst / f"run_{run}").exists() else []
    if not b:
        missing.append(f"{j['out']}/run_{run}")
    elif a != b or any(sha(src / f"run_{run}" / x) != sha(dst / f"run_{run}" / x) for x in a):
        mism.append(f"{j['out']}/run_{run}")

# 2. the Asus driver did not also run a merged fleet (no OK line for it in run.log)
asus_ran = set()
for line in (PKG / "run.log").read_text(encoding="utf-8").splitlines():
    if '"run_name"' in line and '"skipped": false' in line:
        try:
            asus_ran.add(json.loads(line.split(" ", 2)[2])["run_name"])
        except Exception:
            pass
both_ran = sorted(mset & asus_ran)

# 3. Lawrencium outcomes over the whole main array
st = {}
for r in res.values():
    k = "OK" if r.get("status") == "OK" else ("skipped" if r.get("skipped") else str(r.get("status")))
    st[k] = st.get(k, 0) + 1

# 4. main-array wall time from Lawrencium accounting
rows = [l.split("|") for l in (OUT / "sacct_lr_20261216.txt").read_text(encoding="utf-8").splitlines() if l.startswith("29017828_")]
t = lambda s: datetime.fromisoformat(s)
first, last = min(t(r[2]) for r in rows), max(t(r[3]) for r in rows)
states = sorted({r[1] for r in rows})

# 5. which column differs in the one-module control (lives and revenues were identical)
cdir = [j for j in L["check"] if j["run_name"] == "control_one_module_limit21"][0]["out"]
a = pd.read_csv(RET / cdir / "fleet_control_one_module_limit21.csv", float_precision="round_trip")
b = pd.read_csv(LR / "references" / "fleet_control_one_module_limit21.csv", float_precision="round_trip")
diffcols = {c: float((a[c] - b[c]).abs().max()) if pd.api.types.is_numeric_dtype(a[c]) else "non-numeric"
            for c in a.columns if not a[c].equals(b[c])}

rep = {
    "merge_log": sys.argv[1], "merge_log_sha256": sha(LR / sys.argv[1]),
    "merged": len(merged), "merged_unique_names": len(mset), "merged_entries_checked": len(merged_idx), "merged_not_in_main_list": notmain, "merged_not_ok_on_lawrencium": notok,
    "merged_files_differing_from_returned": mism, "merged_files_missing_on_this_machine": missing, "merged_fleets_also_run_by_asus": both_ran,
    "lawrencium_main_results": len(res), "lawrencium_main_outcomes": st, "main_array_tasks": len(rows), "main_array_states": states,
    "main_array_first_start": first.isoformat(), "main_array_last_end": last.isoformat(),
    "main_array_wall_hours": round((last - first).total_seconds() / 3600, 4),
    "finished_on_both_machines_in_this_merge": mlog["finished_on_both_machines"], "both_failing_the_rule": mlog["both_failing_the_rule"],
    "one_module_control_columns_differing": diffcols,
}
rep["P-LR-4"] = "held" if (len(L["main"]) == 545 and len(res) == 545 and st.get("OK", 0) == 545 and len(rows) == 545 and states == ["COMPLETED"]) else "failed"
rep["P-LR-6"] = "held" if rep["main_array_wall_hours"] <= 8 else "failed"
rep["P-LR-5_so_far"] = "10 check fleets pass (acceptance); merge overlap " + str(mlog["finished_on_both_machines"]) + ", failing " + str(len(mlog["both_failing_the_rule"])) + "; the 15 guard fleets are compared after the Asus finishes"
rep["clean"] = not (notmain or notok or mism or missing or both_ran) and len(merged_idx) == len(merged)
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "SECOND_READER.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
print(json.dumps(rep, indent=1))
