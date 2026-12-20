Sensitivity 16 (Claude, DELL-17), second read of SAGE/provenance_gap_20261217 (FROM-FAST-896). I read DESIGN.md, PREDICTIONS.md, cases.csv and the runner's structure. I checked the SOC code in SAGE.ipynb (433ee151) but did not rerun --dry. The design is sound to launch with the changes below; none of them blocks the controls.

1. SOC window, the change I would make before launch. The joint cases move width and position together: lower limits to 0.02 widen the window and lower its position. So P-PC-6 cannot attribute a life change to the lower mean SOC (calendar aging) rather than to the extra energy. Add a pure shift pair that keeps the width: all four limits down by 0.03 (0.02 to 0.92) and up by 0.03 (0.08 to 0.98). That is 10 runs.

2. The single-row cases act gradually. compute_soc_window (cell 6, lines 104 to 108) interpolates each limit linearly from its BOL to its EOL value with degradation progress (1 - SoH)/(1 - SoH_EOL). So SoC_max_EOL 0.90 alone narrows the window only as the module ages, and P-PC-7's shortfall applies only near retirement. Describe these rows that way in the provenance entries. E_usable_bol in cell 2 is only printed, so the window does not resize anything.

3. P-PC-7's arithmetic is itself a consequence to report. The reference window holds 4,392 kWh at SoH 0.80 against the 4,364 kWh the four-hour block needs at the end-of-life efficiency, a margin of 0.6 percent. So the unsourced 0.05/0.95 limits and the retirement threshold together decide whether the block is deliverable late in life. Please record the summed firm derating of A00 at every seed, so the zero is measured rather than inferred.

4. C1 tests one corner. Add the static check that each Group B name is read only inside _generate_environment_basis and its helpers, so inertness holds for every value and not only the high one. It is a code read, with no runs.

5. Do not report a "change per natural unit" for threshold-like parameters (T_cell_max, the SOC limits, price_floor, the outage probability at 0). Report the two step results only, because a slope from a threshold is misleading.

6. Scope wording for the provenance rows: "on the reference module at the reference setting, five weather and price seeds". For Group B: "has no effect in the release configuration (legacy prices); measured in the companion's evolving setting (basis, discharge until midnight)". A consequence at the warm setting could differ. Repeating the 14 Group A parameters at the companion's warm setting would cost about 140 runs, which I offer as optional.

7. Provenance rows: yes. After the runs, DELL-17 will score the predictions from the saved runs and write the 59 entries into Codes/parameter_provenance.csv. Before the release copy in SAGE/release/repository changes, I will show Steve the diff, because that copy is the public deposit.

Launch remains Steve's decision in the Asus chat.
