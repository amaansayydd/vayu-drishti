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

## Result

**GEFS's plain mean rain is better than the EFI at picking out heavy-rain days.** Method committed in `7fb63ba`; reproduce with
`uv run vayu obs-years`, `uv run vayu replay --event monsoon_<year>_gefs` for each year, and `uv run vayu hindcast`.

**Deciding score, day-1 AUC (0.5 = chance):** EFI 0.72, plain mean rain 0.79. Difference −0.065, 95 % interval −0.099 to −0.029,
entirely below 0. Mean rain is ahead in each of the four years and on each of forecast days 1–3.

| Day-1 AUC | 2021 | 2022 | 2023 | 2024 | All |
|---|---|---|---|---|---|
| EFI | 0.70 | 0.71 | 0.83 | 0.68 | 0.72 |
| Plain mean rain | 0.75 | 0.79 | 0.87 | 0.75 | 0.79 |
| Corrected mm | 0.70 | 0.69 | 0.82 | 0.71 | 0.72 |

EFI minus corrected rule: +0.006 (−0.047 to +0.073), no difference shown.

| Day 1, 194 heavy-rain taluka-days | Caught | Warnings | False |
|---|---|---|---|
| **August 2025 cut-offs, unchanged:** EFI ≥ 0.6 | 77 | 255 | 190 (75 %) |
| Mean rain ≥ 28 mm | 137 | 440 | 285 (65 %) |
| Corrected mm, 4 of 31 members | 132 | 538 | 384 (71 %) |
| **Equal warnings:** EFI | 77 | 255 | 190 (75 %) |
| Mean rain | 116 | 252 | 142 (56 %) |
| Corrected mm | 98 | 251 | 162 (65 %) |

At equal warnings the CSI difference, EFI minus mean rain, is −0.077 (−0.169 to +0.010). That interval just includes 0, so the size of
the gain in warnings is less certain than the ranking result.

## Why (checked after seeing the result)

"Unusual for the season" is not the same as "heavy". GEFS's own 99th percentile over Nanded is about 81 mm in July and 36–61 mm in the
other months, so the same forecast rain gives a lower EFI in July. But July had 126 of the 194 heavy-rain taluka-days. On 8–13 July
2022, the biggest spell, GEFS forecast up to 48 mm and the EFI reached only 0.60.

| Day-1 AUC within one month | June | July | August | September |
|---|---|---|---|---|
| EFI | 0.70 | 0.74 | 0.86 | 0.67 |
| Plain mean rain | 0.67 | 0.75 | 0.87 | 0.67 |

Inside a month the two are level: the EFI loses by its seasonal adjustment and gains nothing measurable elsewhere. June and August
have few events here.

Other checks: recomputed with separate code, same AUCs; the taluka-mean EFI instead of the highest cell gives the same difference
(−0.065); blocks of 3, 10 or 15 days all keep the interval below 0.

**Also found:**
- **District warnings are not as reliable as 2025 suggested.** EFI, day 1: 13 of 36 district warnings came true, 71 event days missed.
  Mean rain ≥ 28 mm: 25 of 50, 59 missed.
- **IMD's date stamp:** in all four years the forecast matches IMD's *next* date best (correlation 0.50–0.67, against 0.28–0.58 for the
  same date), as in all three 2025 periods. So IMD most likely stamps the day its 24 h ends. IMD should still confirm.

**Limits:** heavy rain is defined by a fixed 64.5 mm. For damage that depends on what a place is used to, the EFI may still be useful; that is
not tested here. One district, one model at 25 km. The EFI climate has three years here, against four in the 2025 replays.

## What it means for the tool

Warnings should be triggered by the forecast rain amount, with the EFI shown beside it as "how unusual is this". Done on 31 Dec 2026:
[rain_colour_rule.md](rain_colour_rule.md).
