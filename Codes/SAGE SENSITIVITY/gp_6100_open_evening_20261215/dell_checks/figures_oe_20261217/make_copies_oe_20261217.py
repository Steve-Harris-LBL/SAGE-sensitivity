# -*- coding: utf-8 -*-
"""Write the dated copies (_oe_20261217) of the four drawing scripts into this folder.

Each replacement is exact text that must occur exactly once in the original. Three kinds:
  relocate  - the copy lives in this folder, so path constants computed from __file__ are re-anchored to the same targets;
  output    - outputs go to the folder named by OE_FIG_OUT (never the original folders, never a live document);
  inputs    - OE_FIG_INPUTS=october keeps every October input; OE_FIG_INPUTS=oe re-points the evolving half only.
The original's sha256 and every replacement are recorded in DATED_COPIES.json. DELL-17, 2026-12-17.
"""
import hashlib, json, time
from pathlib import Path
H = Path(__file__).resolve().parent
SENS = H.parents[2]
OPS = SENS / "_ops"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
MODE = ('import os as _os\n_MODE = _os.environ["OE_FIG_INPUTS"]\nassert _MODE in ("october", "oe"), _MODE\n'
        '_OE = SENS / "gp_6100_open_evening_20261215"\n'
        '_OE_FITS = _OE / "analysis" / "fit_open_evening" / "fits" / "first_block_refit_tight_20261216_182959"\n'
        '_OE_V1 = _OE / "dell_checks" / "revision_numbers_20261217" / "runs" / "v1_new"\n'
        'ARM_FITS = {} if _MODE == "october" else {"evolving": _OE_FITS}  # evolving half only; static stays October\n')

COPIES = {
 "sens15_20261008/refigure_rename_20261008.py": [
  ("relocate", 'SENS = HERE.parents[1]\n', 'SENS = HERE.parents[2]\n'),
  ("inputs", 'V = SENS / "_ops" / "review_loop2_20261003" / "verify"\n',
   MODE + 'V = SENS / "_ops" / "review_loop2_20261003" / "verify" if _MODE == "october" else _OE_V1\n'),
  ("output", 'O = HERE / "figures_rename"\n', 'O = Path(_os.environ["OE_FIG_OUT"])\n'),
  ("output", 'MAIN = SENS / "SAGE sensitivity companion.docx"\n', 'MAIN = HERE / "source" / "live_main_8167ec8f.docx"  # never the live file\n'),
  ("output", 'SI = SENS / "SAGE sensitivity companion SI.docx"\n', 'SI = HERE / "source" / "live_si_e7e58edc.docx"  # never the live file\n'),
  ("inputs", 'e = load(F / f"effects_{arm}_rmst.json")["params"]', 'e = load(ARM_FITS.get(arm, F) / f"effects_{arm}_rmst.json")["params"]'),
  ("inputs", 'load(F / f"ranks_marcus_{arm}_rmst.json")["parameters"]', 'load(ARM_FITS.get(arm, F) / f"ranks_marcus_{arm}_rmst.json")["parameters"]'),
  ("output", 'if __name__ == "__main__":\n    sys.exit(main("--go" in sys.argv))', 'if __name__ == "__main__":\n    sys.exit("dated copy: main() writes the live documents and is disabled; call draw_figure2 / draw_figure_s1")'),
 ],
 "pen_refit_20261004/make_figures_refit.py": [
  ("relocate", 'SENS = H.parents[1]\n', 'SENS = H.parents[2]\n'),
  ("relocate", 'OLD = H.parent / "claude_response_20261003" / "figures"\n', 'OLD = SENS / "_ops" / "claude_response_20261003" / "figures"\n'),
  ("output", 'O = H / "figures_refit"\n', MODE + 'O = Path(_os.environ["OE_FIG_OUT"])\n'),
  ("inputs", 'hp = load(F / f"fit_{arm}_{r}_final.json")["held_pred"]', 'hp = load(ARM_FITS.get(arm, F) / f"fit_{arm}_{r}_final.json")["held_pred"]'),
  ("inputs", 'e = load(F / f"effects_{arm}_rmst.json")["params"]', 'e = load(ARM_FITS.get(arm, F) / f"effects_{arm}_rmst.json")["params"]'),
  ("inputs", 'load(F / f"ranks_marcus_{arm}_rmst.json")["parameters"]', 'load(ARM_FITS.get(arm, F) / f"ranks_marcus_{arm}_rmst.json")["parameters"]'),
  ("output", '(H / "FIGURES_REFIT.json")', '(O / "FIGURES_REFIT.json")'),
 ],
 "battery_reader_revision_20261010_codex/figure_calendar.py": [
  ("relocate+output", "H=Path(__file__).resolve().parent;C=H.parents[3]\n",
   "import os\nH=Path(os.environ['OE_FIG_OUT']);C=Path(__file__).resolve().parents[4]  # C = Codes, as the recorded run directories assume\n"
   "_MODE=os.environ['OE_FIG_INPUTS'];assert _MODE in ('october','oe'),_MODE\n"),
  ("inputs", "S=H.parent/'calendar_shape_20261003/v2'\nscore=json.loads((S/'SCREEN_SCORE_20261005.json').read_text())\n",
   "S=C/'SAGE sensitivity/_ops/calendar_shape_20261003/v2'\n"
   "SCORE_FILE=S/'SCREEN_SCORE_20261005.json' if _MODE=='october' else C/'SAGE sensitivity/gp_6100_open_evening_20261215/analysis/SCORE_OPEN_EVENING.json'\n"
   "score=json.loads(SCORE_FILE.read_text()) if _MODE=='october' else json.loads(SCORE_FILE.read_text(encoding='utf-8'))['shape']\n"),
  ("relocate", "p=C/score['runs'][run]['directory']/('fleet_'+run+'.csv')",
   "p=C/score['runs'][run]['directory'].replace('SAGE\\\\SAGE SENSITIVITY','SAGE sensitivity')/('fleet_'+run+'.csv')  # October records name the pre-move folder"),
  ("inputs", "'source_score':str(S/'SCREEN_SCORE_20261005.json'),'score_sha256':hashlib.sha256((S/'SCREEN_SCORE_20261005.json').read_bytes()).hexdigest()",
   "'source_score':str(SCORE_FILE)+('' if _MODE=='october' else ' [shape]'),'score_sha256':hashlib.sha256(SCORE_FILE.read_bytes()).hexdigest()"),
 ],
 "claude_response_20261003/make_figures.py": [
  ("relocate", "S=H.parents[1]\n", "S=H.parents[2]\n"),
  ("inputs", "V=H.parent/'review_loop2_20261003/verify'\n",
   "import os\n_MODE=os.environ['OE_FIG_INPUTS'];assert _MODE in ('october','oe'),_MODE\n"
   "V=S/'_ops/review_loop2_20261003/verify' if _MODE=='october' else S/'gp_6100_open_evening_20261215/dell_checks/revision_numbers_20261217/runs/v1_new'\n"),
  ("output", "O=H/'figures';O.mkdir(exist_ok=True)\n", "O=Path(os.environ['OE_FIG_OUT']);O.mkdir(parents=True,exist_ok=True)\n"),
  ("output", "(H/'figure_manifest.json')", "(O/'figure_manifest.json')"),
  ("relocate", "V/'v8_archive_facts.json'", "S/'_ops/review_loop2_20261003/verify/v8_archive_facts.json'"),  # hashed into the manifest only; not drawn
 ],
}

record = {}
for rel_path, reps in COPIES.items():
    orig = OPS / rel_path
    text = orig.read_text(encoding="utf-8")
    for kind, old, new in reps:
        c = text.count(old)
        assert c == 1, (rel_path, kind, c, old[:70])
        text = text.replace(old, new)
    head = (f"# DATED COPY (oe_20261217) of SAGE sensitivity/_ops/{rel_path}\n# original sha256 {sha(orig)}\n"
            "# Changed lines are listed in DATED_COPIES.json (relocate / output / inputs); every other line is the original's.\n")
    if text.startswith("# -*- coding"):
        first, rest = text.split("\n", 1); text = first + "\n" + head + rest
    else:
        text = head + text
    dest = H / (Path(rel_path).stem + "_oe_20261217.py")
    dest.write_text(text, encoding="utf-8")
    record[dest.name] = {"original": "SAGE sensitivity/_ops/" + rel_path, "original_sha256": sha(orig), "copy_sha256": sha(dest),
                         "replacements": [{"kind": k, "old": o, "new": n} for k, o, n in reps], "written": time.strftime("%Y-%m-%d %H:%M:%S")}
    print(dest.name, sha(orig)[:16], len(reps), "replacements")
(H / "DATED_COPIES.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
