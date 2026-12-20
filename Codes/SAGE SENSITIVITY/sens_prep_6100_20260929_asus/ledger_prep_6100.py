"""One ledger row for the sensitivity preparation on the 6,100 kWh reference (Sage 24, STEVE_ASUS, 2026-09-29); usual refusals."""
import csv, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import binding_6100 as bnd  # noqa: E402

LEDGER = bnd.CODES / "sage_paper_ledger.csv"
reg = {r["id"] for r in json.loads((HERE / "registry_rows_prep_6100_20260929.json").read_text(encoding="utf8"))}
F = str(HERE.relative_to(bnd.CODES)).replace("\\", "/") + "/"
row = {"id": "sensitivity_6100_driver_ready_and_four_design_constraints_20260929",
       "finding": ("The sensitivity driver is ported to the 6,100 kWh total-loss-charge reference and proven by two smokes: at the reference point with the production seeds it "
                   "reproduces the production baseline fleet's modules exactly, and with every coordinate moved every override reaches the executed model in both price arms, "
                   "modules paired by identity, seed and rack. Four constraints on the design follow from the complete model at this size: the legacy calendar coordinates are "
                   "dead (only the whole calendar amplitude can be varied until shape directions are defined); on fixed hardware the efficiency coordinate cannot go below "
                   "0.9441 without breaking the four-hour retirement sizing, against the old low end of 0.92; the old absolute price span excludes the new reference price; "
                   "and the cycling adapter's amplitude also scales break-in, which stays inactive at these duties (no module-day near the 2 EFC/day gate)."),
       "claim_sentence": "Not a claim sentence: preparation record for the companion's revised design.",
       "numbers": "; ".join(sorted(reg)),
       "provenance": F + " (READINESS_ASUS_6100.md, BINDING_6100.json, SMOKE_REFERENCE.json, SMOKE_VARIANT.json, CONTROLS_SEEDS.json, pilot_design_6100_PROPOSED.json)",
       "paper_section": "sensitivity companion Methods (design), pending the lane's and Steve's rulings", "status": "open: the pilot design is a proposal; nothing launched",
       "date_found": "2026-09-29", "blocking": "no", "notes": "Answer to FROM-DELL17-810. Written by Sage 24 on STEVE_ASUS."}
if not LEDGER.read_bytes().endswith(b"\n"):
    sys.exit("REFUSING: the ledger does not end in a newline")
with LEDGER.open(newline="", encoding="utf-8") as fh:
    rd = csv.reader(fh); header = next(rd); existing = {r[0] for r in rd if r}
if list(row) != header or row["id"] in existing:
    sys.exit("REFUSING: header differs or id exists")
with LEDGER.open("a", encoding="utf-8", newline="") as f:
    csv.DictWriter(f, fieldnames=header, quoting=csv.QUOTE_ALL, lineterminator="\n").writerow(row)
with LEDGER.open(newline="", encoding="utf-8") as fh:
    print("appended once:", [r[0] for r in csv.reader(fh) if r].count(row["id"]) == 1)
