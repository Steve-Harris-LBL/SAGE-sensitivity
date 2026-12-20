# Before the calculations: cycling scenario checks

Written before running this folder's scenario computation, 2026-09-28, DELL-17. No fleet simulation or fit is launched.

P1: The source case is reproduced by the proposed normalized coordinates (all multipliers 1, beta equal to the source beta).
P2: At a declared reference exposure of 1000 EFC, depth 0.6 and rate 0.2C, varying beta or either shape multiplier leaves the loss unchanged when the anchor-loss ratio is held fixed. This is an algebraic control, not a prediction of real battery life.
P3: Multiplying the anchor loss multiplies the constant-stress and variable-stress cycle loss at every point by that factor when quality is held fixed. Splitting a constant-stress interval does not alter the exact virtual-exposure update.
P4: A broad depth-slope multiplier reaching 2 will put the source's signed-rate zero inside a normal operating-depth region. The proposed narrower upper value 1.25 should keep the signed rate positive for depths at least 0.28 and C-rates up to 0.2 for every chosen rate multiplier; the source itself has a root at shallower depths. Neither the source nor the proposal can pass a positive-signed-rate guard over all depths from 0 to 1.
P5: Within the low-rate region C <= 0.2, changing the rate coefficient from half to twice the source value, at fixed reference loss, will change constant-stress loss by less than 2% on the checked depth range 0.28 to 0.90. If held, this describes the fixed functional form at low rates, not an experimentally established lack of rate sensitivity.

Proposed coordinates, explicitly assumed scenarios and not confidence intervals: reference loss ratio 0.5 to 2 (log uniform); cycling exponent 0.5 to 1.5 (linear); depth-slope multiplier 0.5 to 1.25 (linear); C-rate-term multiplier 0.5 to 2 (log uniform). Reference F,D,C are normalization conventions, not an empirical calibration or an inferred fleet life. Preserve the exact baseline coefficients when coordinates equal their source values. The amplitude and exponent are independent at the reference point only.
