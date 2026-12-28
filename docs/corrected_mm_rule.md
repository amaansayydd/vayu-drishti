# Bias-corrected millimetre rule vs the EFI

**Question:** does comparing GEFS with its own climate (the EFI) add anything over simply correcting GEFS for
raining too little? The old comparison, against a fixed 64.5 mm, could not answer that: GEFS almost never
reaches 64.5 mm at 25 km, so that rule never fires.

## Method, fixed before scoring (28 Dec 2026)

Committed with the code before the rule was run on any forecast. Already known at that point, so this is not a
blind test: EFI scores for all three periods, and that GEFS's plain mean rain ranks days about as well as the EFI
(day-1 AUC 0.75 / 0.70 / 0.71 against 0.75 / 0.74 / 0.63 for August / September / June–July).

1. **Correction:** quantile matching. Per lead day, find the raw GEFS amount that members reach as often as IMD's
   taluka means reach 64.5 mm. A member's taluka rain is its wettest cell, as in the fixed rule.
2. **Fitted on August only**, the month that also chose the EFI cut-offs, then applied unchanged to September
   and June–July. August scores are therefore in-sample for both rules; only the other two are tests.
3. **Two versions:**
   - *Half of members*: warn if ≥ 50 % of members pass, the fixed rule's own cut-off. Nothing else is chosen.
   - *Matched warnings*: the member share that gives the same number of August day-1 warnings as the EFI (57).
     **This is the main comparison**, because a rule that warns more often catches more by default.
4. **Scores:** same as before (IMD taluka mean ≥ 64.5 mm, ±1 day). Day 1 is the headline; days 2–3 are also
   reported. CSI = correct warnings / (warnings + misses).
5. **Deciding:** AUC on the two test periods together, day 1, with a 95 % interval from resampling 5-day blocks.
   If the interval includes 0, we say the EFI has **not been shown** to beat the corrected rule.
6. EFI colours, cut-offs and dashboard proposals stay as they are whatever this shows.
