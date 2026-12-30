# EFI vs millimetre rules on four more monsoons (2021–24)

**Question:** on 2025 alone (41 heavy-rain taluka-days) we could not tell whether the EFI adds anything over plain GEFS rain
([corrected_mm_rule.md](corrected_mm_rule.md)). June–September 2021–24 has 194. Does the answer change?

## Method, fixed before scoring (30 Dec 2026)

Committed with the code before any EFI was computed for these years. Known beforehand: all the 2025 results, and IMD's heavy-rain
counts per month and year. The 2021–24 forecasts had been used to fit the correction, but never scored.

1. **Data:** 488 GEFS runs, 1 June–30 September of each year, forecast days 1–3; IMD's final gridded rain.
2. **Each year is held out.** Its EFI climate, its millimetre correction and its equal-warning cut-offs come from the other three
   years. The EFI therefore uses 93 runs (2,883 samples), not 124.
3. **Three rules:** the EFI; plain mean rain (GEFS's ensemble mean over the taluka); the corrected millimetre rule.
4. **Deciding score:** day-1 AUC, EFI minus **plain mean rain**, all four years, 95 % interval from resampling 5-day blocks. Plain
   mean rain is the rival because it did best in 2025. Interval above 0: the EFI is better. Below 0: it is worse. Includes 0:
   still not shown.
5. **Also reported, whatever they show:**
   - EFI minus corrected rule, same score;
   - warnings with every cut-off carried over from August 2025 unchanged (EFI ≥ 0.6, mean ≥ 28 mm, 4 of 31 members);
   - warnings when each millimetre rule is cut to warn as often as the EFI does in the other three years, compared by CSI
     (warned and right / warned or right), same kind of interval;
   - each year and forecast days 2–3.
6. Scoring as before: IMD taluka mean ≥ 64.5 mm, ±1 day. Colours and cut-offs do not change because of this test.
