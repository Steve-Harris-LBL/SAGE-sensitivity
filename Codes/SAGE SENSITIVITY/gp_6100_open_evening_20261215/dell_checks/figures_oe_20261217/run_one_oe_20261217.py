# -*- coding: utf-8 -*-
"""Draw one figure with one input set, in its own process (rcParams of one script never leak into another).
    python run_one_oe_20261217.py <october|oe> <main1|main2|main3|si1|si2>
Writes into out/<mode>/<figure>/. DELL-17, 2026-12-17."""
import os, sys, runpy, importlib.util
from pathlib import Path
H = Path(__file__).resolve().parent
mode, fig = sys.argv[1], sys.argv[2]
out = H / "out" / mode / fig; out.mkdir(parents=True, exist_ok=True)
os.environ["OE_FIG_INPUTS"] = mode; os.environ["OE_FIG_OUT"] = str(out)

def imp(name):
    spec = importlib.util.spec_from_file_location(name, H / f"{name}.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

if fig == "main1":      # main Figure 1: draw_figure2 of the 2026-10-08 rename script, with the new two-line label
    m = imp("refigure_rename_20261008_oe_20261217")
    order = m.static_order(m.REFIT)
    png = m.draw_figure2(m.effect_rows(m.REFIT, order), order, dict(m.LABELS, cycle_anchor_ratio=m.NEW_LABEL))
    (out / "figure.png").write_bytes(png)
    import json; (out / "rows.json").write_text(json.dumps({"order": order, "rows": m.effect_rows(m.REFIT, order)}, indent=1), encoding="utf-8")
elif fig == "si2":      # SI Figure S2: draw_figure_s1 of the same script, new label
    m = imp("refigure_rename_20261008_oe_20261217")
    (out / "figure.png").write_bytes(m.draw_figure_s1(dict(m.LABELS, cycle_anchor_ratio=m.NEW_LABEL)))
elif fig == "si1":      # SI Figure S1: draw_figure1 of the 2026-10-04 refit script
    m = imp("make_figures_refit_oe_20261217")
    rows = m.parity_rows(m.REFIT)
    import pandas as pd; pd.DataFrame(rows).to_csv(out / "parity_source.csv", index=False)
    m.draw_figure1(rows, "figure"); 
elif fig == "main2":    # main Figure 2: the 2026-10-10 calendar script (writes calendar_service_changes.png)
    runpy.run_path(str(H / "figure_calendar_oe_20261217.py"), run_name="__main__")
    os.replace(out / "calendar_service_changes.png", out / "figure.png")
elif fig == "main3":    # main Figure 3: the 2026-10-03 script (draws four figures; figure3_pairs.png is the one used)
    runpy.run_path(str(H / "make_figures_oe_20261217.py"), run_name="__main__")
    import shutil; shutil.copyfile(out / "figure3_pairs.png", out / "figure.png")
else:
    sys.exit("unknown figure " + fig)
print(mode, fig, "->", out / "figure.png")
