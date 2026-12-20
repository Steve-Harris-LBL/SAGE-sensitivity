# Sensitivity analysis of grid-battery service life and revenue: code

This repository holds the analysis code of

> M. M. Noack and S. J. Harris, "Sensitivity Analysis of Grid-Battery Service Life and Revenue: A Demonstration with SAGE" (submitted to *Batteries*).

The paper demonstrates a strategy for sensitivity analysis: simulate fleets across declared ranges of uncertain parameters, fit Gaussian-process emulators to the results, rank the parameters for each outcome, and check selected predictions with further simulations. The simulator is SAGE, archived separately (see "The simulator" below).

The code here is every script that set up, ran, fitted, scored and checked the paper's simulations, copied unchanged and kept at the relative paths it ran from. It is a record of what was done, not a tidied library. The simulation records, fitted models and scores are archived at Zenodo (see "Data").

## Layout

All paths are under `Codes/`, the root the scripts expect. Many scripts find that root by looking for the folders `_env` and `_relay`; the data archives contain both as empty folders for that reason.

| Folder | What it holds |
|---|---|
| `SAGE SENSITIVITY/sens_prep_6100_20260929_asus/` | Mapping of the ten varied parameters onto SAGE's parameter file (`binding_6100.py`), the campaign driver for one setting (`sens_driver_6100.py`) and the checks made before the runs. |
| `SAGE SENSITIVITY/gp_6100_total_loss_20260929/` | The static-price campaign: design, campaign driver (`gp_campaign_6100.py`), emulator fitting (`fit_gp6100.py`), the validation simulations (`validation_20261003/`) and the additional tests (`asus_lane_sage27/`). |
| `SAGE SENSITIVITY/gp_6100_open_evening_20261215/` | The evolving-price campaign, with discharge allowed until midnight: plan (`PLAN.md`), frozen copies of the simulator and parameters it ran (`frozen/`), driver (`run_open_evening.py`), the cluster runs (`lawrencium/`), the fits and scores (`analysis/`), validation, calendar-shape and fleet-collapse tests, and the second-machine checks (`asus_checks/`, `dell_checks/`). |
| `SAGE SENSITIVITY/_ops/` | Effect calculation and ranking, the tables and figures, the calendar-curve test (`calendar_shape_20261003/v2`) and earlier review checks. |
| `SAGE SENSITIVITY/gp_replacement_20260923/` | Shared fitting helpers (`gpfit_common.py`) used by the scripts above. |
| `_ops/`, top-level `.py` files | Shared helpers: the training policy and the feasible-region check. |
| `software_versions/` | The Python packages installed where the fits were made and where the saved models were re-evaluated. |

## Data

This code is archived at Zenodo as version 1.0.0, DOI 10.5281/zenodo.25434852. The simulation records of both price scenarios, the fitted models and the scores are a separate Zenodo record, DOI 10.5281/zenodo.25434977. `MANIFEST_DATA.csv` lists every file in that record with its size and SHA-256 hash.

## Which records give which results

Section S9 of the Supplementary Material gives the full mapping. In brief:

- **Static prices.** `gp_6100_total_loss_20260929` holds the simulations (`runs_static/`, 660 fleets). The reported fits are in `fits/first_block_refit_tight_20261003_171442` and the original fits in `fits/first_block_20261003_094347`.
- **Evolving prices.** `gp_6100_open_evening_20261215` holds the simulations (`runs_evolving/`, 660 fleets; the 105 run on the Lawrencium cluster were merged in from `lawrencium/`). The reported fits are in `analysis/fit_open_evening/fits/first_block_refit_tight_20261216_182959` and the original fits in `analysis/fit_open_evening/fits/first_block_registered_rule_20261216_203711`.
- **Effects and ranks** come from joint posterior draws of the saved models. Revenue draws are converted to dollars before differences are taken.
- **Validation, calendar-curve and simplification tests** (Supplementary Sections S13 to S15) are in the `validation`, `shape`, `collapse` and `calendar_shape_20261003/v2` folders named above, each with its design, frozen scorer and score.
- **Numbers revised for the evolving-price rerun** were recomputed by `gp_6100_open_evening_20261215/dell_checks/revision_numbers_20261217/`. That folder's README lists the script and output file of every number, and its known-answer controls.

The older static-price folder `gp_6100_total_loss_20260929` also contains a `runs_evolving/` folder. That is the earlier evolving-price campaign, in which discharge had to end by 21:00. The paper does not use it; it is kept because some October scripts read it.

## The simulator

Every simulation ran SAGE's notebook with SHA-256 `433ee151d1ef1c3e3b802e6f7594f4e8100e3344f1d3f34d9db377591b41ec61` and the calibrated parameter file with SHA-256 `3dab9e4ea34f92ca0f34e41aa4ddc1e801581c54f770d938afbbb115d67ad660`. Both are in the SAGE software release v1.0.0 (GitHub https://github.com/Steve-Harris-LBL/SAGE; Zenodo DOI 10.5281/zenodo.25431387), and the evolving-price campaign keeps its own copies in `frozen/`. Each run also stores the parameter values changed for it.

The parameter provenance file in `parameter_provenance.csv` here is a later version than the one in SAGE v1.0.0. On 18 December 2026 its sensitivity and notes columns were revised for 59 parameters to record what this study's checks found. No parameter value, class or source changed. SAGE v1.0.0 keeps the earlier file (SHA-256 beginning `bdd42c9c`) because the SAGE paper prints that digest; this one begins `c8f0c3dc`.

## Requirements

The simulations used Python 3.13 with NumPy and pandas. The emulators used gpCAM and fvGP with NumPy, SciPy and Matplotlib. `software_versions/` lists the installed packages; the fits were made on one workstation, and `software_versions/EXACT_ASUS_ENVIRONMENT.txt` explains what is and is not known about that installation.

## Checking the archive

`verify_release.py` checks every file of the data archives against `MANIFEST_DATA.csv` (size and SHA-256), using only the Python standard library:

```
python verify_release.py PATH_TO_UNZIPPED_DATA
```

The scripts contain paths from the authors' computers. Read a script's arguments and output paths before running it, and run it in a fresh copy of the unzipped data. Inspecting the results needs no new simulations or fits.

## Citing

Please cite the paper and the archived version; `CITATION.cff` gives both.

## License

BSD 3-Clause License. Copyright (c) 2026, The Regents of the University of California, through Lawrence Berkeley National Laboratory. See `LICENSE`.

## Funding

This material is based upon work supported by the U.S. Department of Energy, Office of Electricity (OE), Energy Storage Division.
