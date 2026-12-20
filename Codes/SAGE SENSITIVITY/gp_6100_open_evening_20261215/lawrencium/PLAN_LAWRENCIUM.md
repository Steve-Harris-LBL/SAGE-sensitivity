# Running part of the open-evening rerun on Lawrencium

Written by Sensitivity 16 on DELL-17, 2026-12-15, before anything in this folder has run on Lawrencium.

## Authority

Steve, typed on DELL-17 at about 22:30 on 2026-12-15: "Take advantage of both Lawrencium and Asus, even though I am now typing on Dell."
Earlier the same day he had said "ok, leave it on the Asus" after DELL-17 advised against moving the run. This order supersedes that one. Submitting to Lawrencium is a new launch from the Asus, so by the standing rule it still needs Steve's yes typed in the Asus chat, and the Lawrencium certificate needs his own renewal on the Asus.

## What changes and what does not

The Asus driver keeps running untouched. Lawrencium runs the jobs the Asus has not reached, from the end of the Asus's order backward, through the same function the Asus calls (`run_open_evening.one_w`) on the same job entries from `JOBS.json`. Physics, seeds, overrides and in-run checks are the Asus's. Lawrencium writes only under `lr_out/`. Returned fleets are copied into place by `merge_lr.py`, which never overwrites an Asus file. The Asus driver skips a fleet whose summary already exists, so no restart is needed. Each merged summary names the Lawrencium node in its `machine` field, and every merge writes a log listing the fleets it brought in.

## The gate, fixed before any Lawrencium run

Ten check fleets run first: the three controls (limit 21:00, whose Asus tables equal the stored tables byte for byte) and seven fleets at limit 24 that the Asus has already finished. `acceptance_lr.py` compares each with the Asus table:

- **byte_identical**: the tables are equal byte for byte.
- **within_tolerance**: the same modules in the same order, with identical ids, seeds, retired and censored flags. Every module's service life is within one simulated day, every module's revenue is within 0.1%, and every fleet response is within 0.01%.
- **fail**: anything else.

Each of those limits comes from one allowance: a retirement shifted by up to one day. All of them sit below the three significant figures the companion reports. If any check fleet fails, the acceptance job cancels the main array, and nothing from Lawrencium is used. Every fleet that both machines finish is compared by the same rule at merge time, and a single failure stops the merge. The rule was tested on DELL-17 before release on ten constructed cases: identical, 1e-12, half a day, two days, revenue 1e-4 and 2e-3, a fleet response 5e-5 and 1e-3, a changed seed, and a missing fleet. It passed the five that should pass and failed the five that should fail (`_scratch/oe_lr_test_20261215/`).

## Predictions, registered before the run

- **P-LR-1**: all three control fleets pass the gate on Lawrencium, at least within tolerance.
- **P-LR-2**: at least one of the ten check fleets is NOT byte-identical, because Linux and Windows use different math libraries for exponentials and logarithms. A byte-identical result on all ten would refute this, and that would be the better outcome.
- **P-LR-3**: the gate passes, so the main array runs.
- **P-LR-4**: no Lawrencium fleet fails.
- **P-LR-5**: every fleet finished on both machines passes the rule.
- **P-LR-6**: the main array (about 720 fleets, about 335 stored core-hours) finishes within 8 hours of its first task starting.

P-OE-1 to P-OE-8 in `../PLAN.md` are unchanged and are scored on the merged set.

## Cost

About 335 core-hours on the sagebess allocation, plus about 40 for the check set. Lawrencium time that has to be discarded if the gate fails is at most the check set's.
