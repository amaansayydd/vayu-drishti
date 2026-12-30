# Bias-corrected millimetre rule vs the EFI

**Question:** does comparing GEFS with its own climate (the EFI) add anything over simply correcting GEFS for
raining too little? The old comparison, against a fixed 64.5 mm, could not answer that: GEFS almost never
reaches 64.5 mm at 25 km, so that rule never fires.

**Superseded, 30 Dec 2026:** on 2021–24, with 194 heavy-rain taluka-days, plain mean rain beat the EFI, and the season adjustment
praised below turned out to be its weakness. See [hindcast_2021_24.md](hindcast_2021_24.md).

**Answer on 2025 alone (28 Dec 2026): not shown.** With the correction learned from 2021–24, the EFI ranks days somewhat better
than the corrected rule, but the interval just includes 0. GEFS's plain mean rain, uncorrected, ranks them as well as the
EFI. What the EFI did do on the tests is give fewer false warnings with a cut-off chosen in August. The final result is
in the last section; the first version, fitted on August alone, comes before it.

## First version: fitted on August. Method, fixed before scoring (28 Dec 2026)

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

## First version: result

**The EFI has not been shown to beat the corrected rule.** Method committed in `a5999a1`; reproduce with
`uv run vayu corrected-mm --fit august` (about 4 s).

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

## Refit on 2021–24: method, fixed before scoring (28 Dec 2026)

The first version learned its correction from one very wet month. This one uses IMD's final gridded rain for June–September
2021–24 (`uv run vayu obs-years`) and the GEFS runs already used as the EFI's climate. No 2025 rain enters the correction.

Known when this was written: everything above, and how many heavy-rain taluka-days IMD has per month in 2021–24 (194 in
all, only 6 of them in August). The refitted rule had not been scored.

1. **Main version:** one correction per lead day from all June–September days of the four years. The
   ±15-day window the EFI uses would leave some dates with only a handful of heavy days to fit on.
2. **Second version, reported either way:** the same ±15-day window as the EFI.
3. **Cut-offs as before:** half of members (now nothing at all is chosen on 2025), and matched to the EFI's 57 August
   warnings (so August stays out of the test for that one).
4. **Deciding score:** day-1 AUC, EFI minus corrected rule, 95 % interval from 5-day blocks. It uses no cut-off, and neither
   rule's score has seen 2025, so **all three periods count**. The two tests alone are also reported. If the interval includes
   0, the EFI is still not shown to be better; if it lies entirely below 0, the corrected rule is better and we say so.

Limits known in advance: IMD's 2021–24 data is the final product, 2025 is the provisional one, and they may differ.

## Refit on 2021–24: result

**By the rule set in advance, the EFI is still not shown to be better.** Method committed in `5423c9b`; reproduce with
`uv run vayu obs-years` and `uv run vayu corrected-mm` (about 11 s).

| Day-1 AUC (0.5 = chance) | EFI | Corrected mm | Plain mean rain | EFI minus corrected (95 % interval) |
|---|---|---|---|---|
| **All three periods (deciding)** | 0.81 | 0.71 | 0.82 | **+0.10 (−0.01 to +0.20)** |
| Two tests alone | 0.67 | 0.61 | 0.70 | +0.06 (−0.10 to +0.28) |
| All three, ±15-day window fit (second version) | 0.81 | 0.63 | 0.82 | +0.19 (+0.02 to +0.26) |

The second version's interval excludes 0, but it was not the deciding one, and a correction fitted on so few heavy days is
a weak rival. AUC over all three periods is higher than within any one because August was both wetter and forecast wetter.

**Plain mean rain matches the EFI** (exploratory): EFI minus mean rain is −0.01 (−0.05 to +0.02). So the EFI's lead over the
corrected rule is not evidence that comparing with the model's climate helps. The corrected rule counts members above one
amount, and on 45 % of the heavy-rain cases no member gets there (84 % of all cases), so it cannot tell those apart.

| Day 1, matched to August's 57 EFI warnings | EFI: caught / warnings / false | Corrected mm | Plain mean ≥ 28 mm (exploratory) |
|---|---|---|---|
| August (sets the cut-offs, not a test) | 19 of 30 / 57 / 30 | 17 of 30 / 56 / 37 | 19 of 30 / 57 / 32 |
| September | 3 of 4 / 16 / 13 | 3 of 4 / 13 / 10 | 3 of 4 / 15 / 12 |
| June–July | 1 of 7 / 2 / 1 | 1 of 7 / 35 / 34 | 1 of 7 / 26 / 25 |
| **Two tests together** | **4 of 11 / 18 / 14** | **4 of 11 / 48 / 44** | **4 of 11 / 41 / 37** |

- **The EFI's best case:** set in August, both millimetre rules over-warn in July, when that much rain in GEFS is more
  normal (its climate's 99th percentile is 86 mm on 22–26 July, 56 mm in the August replay); the EFI adjusts for that. But 31 of the corrected rule's 44 false warnings fall in one wet spell,
  22–26 July, so this is one episode, not a pattern.
- **The cost:** the corrected rule caught 4 of 7 (day 2) and 2 of 7 (day 3) in June–July, with 43 and 16 false warnings. The
  EFI caught none.
- **Half of members** (nothing chosen on 2025): 1 of 41 caught. Correcting the amounts alone does not give a usable rule; it
  also needs a low member share (here 4 of 31).
- **The correction varies by year:** 64.5 mm corresponds to 46 mm in GEFS over the four years, but 36 mm in 2022 alone and
  62 mm in 2024.

**Settled since:** see [hindcast_2021_24.md](hindcast_2021_24.md).
