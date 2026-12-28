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

## Result

**The EFI has not been shown to beat the corrected rule.** Method committed in `a5999a1`; reproduce with
`uv run vayu corrected-mm` (about 4 s).

In August, 40 mm in GEFS stood for 64.5 mm in IMD's data (day 1). Matching the EFI's 57 August warnings gave a
cut-off of 7 of 31 members (53 warnings, the closest possible).

| Day 1 | EFI: caught / warnings / false | Corrected mm, matched | Corrected mm, half of members |
|---|---|---|---|
| August (fitted here, not a test) | 19 of 30 / 57 / 30 | 17 of 30 / 53 / 31 | 3 of 30 / 7 / 4 |
| September | 3 of 4 / 16 / 13 | 3 of 4 / 13 / 10 | 0 of 4 / 0 / 0 |
| June–July | 1 of 7 / 2 / 1 | 1 of 7 / 29 / 28 | 0 of 7 / 2 / 2 |
| **Two tests together** | **4 of 11 / 18 / 14** | **4 of 11 / 42 / 38** | 0 of 11 / 2 / 2 |

**The deciding score:** on the two tests, day-1 AUC is 0.67 for the EFI and 0.65 for the corrected rule. The
difference is +0.03 (rounded separately), 95 % interval −0.12 to +0.19, which includes 0.

What speaks for the EFI:
- Same rain caught on the tests with fewer false taluka warnings: 14 against 38. But 16 of the 38 came from one
  day (25 July, every taluka), so this rests on very few storms. IMD dates that storm's heavy rain 27 July, just
  outside the ±1-day window.

What speaks against it:
- **Longer leads:** in June–July the corrected rule caught 3 of 7 at day 2 and 2 of 7 at day 3; the EFI caught none.
  The price was 38 and 10 false warnings.
- **District level, day 1, tests:** the corrected rule warned on 7 days, 5 came true, 10 event days were missed. The
  EFI warned on 3, all came true, 12 were missed.
- **Plain mean rain, no correction** (exploratory, tried after seeing the results): AUC 0.70 on the tests. Cut to give 57
  August warnings (≥ 28 mm) it also catches 4 of 11, with 37 false.

The correction itself does not travel well: fitted on other months, 64.5 mm would be 46 mm (September) or 52 mm
(June–July) in GEFS. The EFI needs no rainfall observations to set up, which is a practical advantage, not a skill one.

**Limits:** 11 heavy-rain taluka-days from a handful of storms, provisional IMD data, one model, one district.
**To settle it:** fit the correction on IMD's 2021–24 rainfall, the EFI's own climate years, and score more seasons.
