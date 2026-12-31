# Reducing false alarms: what we tried (Dec 2026)

**Problem:** with the EFI colour rules chosen on August 2025, about half of August's day-1 taluka warnings
were false alarms (FAR 0.53). On September (out-of-sample) it was 0.81: on 26 Sep all 16 talukas were
coloured, and only 3 got heavy rain (≥ 64.5 mm).

**Method:** every candidate rule was chosen on one month and scored on the other, so no number below is
tuned on the month it is scored on. Scores pool forecast days 1–3. Each warning is matched against IMD
heavy rain in the same taluka within ±1 day (IMD's date stamp is unverified). CSI = hits / (warnings +
misses). Script: the rule search was run ad hoc from `vayu.replay.verify` with a boolean rule Series.

## 1. Stricter or different taluka thresholds: rejected

| Rule (chosen on one month) | Chosen on | Score there | Other month |
|---|---|---|---|
| Highest EFI ≥ 0.60 (current) | Aug | POD 0.38, FAR 0.56, CSI 0.28 | Sep: POD 0.75, FAR 0.82, CSI 0.17 |
| Mean EFI ≥ 0.35 | Aug | CSI 0.33, FAR 0.66 | Sep: FAR 0.94, CSI 0.06 |
| Highest EFI ≥ 0.55 and SOT ≥ −0.25 | Aug | CSI 0.33, FAR 0.55 | Sep: FAR 0.81, CSI 0.18 |
| Highest EFI ≥ 0.70 (with or without SOT or ≥ 99th-percentile members) | Sep | CSI 0.20–0.21, FAR 0.75–0.77 | Aug: POD 0.04–0.11, CSI 0.04–0.10 |

Also tried: the share of members above the model's 90th and 99th percentiles, alone and combined with the
EFI. Nothing cut September's false alarms without losing most of August's hits.

## 2. Run-to-run agreement: rejected

The rule "warn only if yesterday's run, at one day longer lead, also had EFI ≥ t" was tried with t =
0.4, 0.5 and 0.6. In August it removed hits faster than false alarms (POD 0.38 → 0.09 at t = 0.6). In
September it barely changed anything.

## 3. Why: the forecast knows when, not where

On 26 Sep every taluka had EFI 0.65–0.83, but the rain fell in patches. Dharmabad (EFI 0.83) got 26 mm;
Loha (EFI 0.81) got 82 mm. At GEFS's 25 km, nothing in the forecast separates the talukas that got the
downpour from those that did not.

Scored at **district level**, the way district warnings are judged (warned if any taluka is coloured; a
hit if IMD shows heavy rain in any Nanded taluka within ±1 day):

| Forecast day | Aug: warned / came true / missed | Sep: warned / came true / missed |
|---|---|---|
| 1 | 5 / 5 / 4 | 1 / 1 / 5 |
| 2 | 5 / 4 / 6 | 3 / 2 / 4 |
| 3 | 1 / 1 / 9 | 2 / 2 / 4 |

District false alarms are rare (2 of 17 warnings over days 1–3). The weakness is misses: warnings come
late.

## 4. What changed

- **District summary** (`vayu/alert/district.py`). When half or more of the talukas are flagged, the
  summary says "heavy rain likely at a few places; the forecast cannot pinpoint which talukas", in
  English and Marathi. Otherwise it names the flagged talukas.
- **Dashboard:** the summary sits above the maps, and the Verification tab shows the district table
  beside the taluka table.
- **Unchanged:** taluka colours and the EFI thresholds. Taluka-level false-alarm numbers are still shown.

## What could actually fix "where"

1. Finer forecasts: NCMRWF NEPS-G at 12 km (September replay via ECDS), and later the
   rain-conserving downscaler.
2. Location-specific climatology (some talukas are wetter or drier than the 25 km cell average).
3. More events. Aug–Sep give only 34 heavy-rain taluka-days, too few to tune anything finer.

## Update, 28 Dec 2026: the untouched June–July test

The rules were committed (`86f9e6e`) before any June–July forecast was downloaded. 67 runs, 1 Jun–6 Aug 2025;
IMD had 7 heavy-rain taluka-days (26 Jun, 22 Jul, 27 Jul).

| Day 1 | Aug (chose the rules) | Sep (used to compare rules) | Jun–Jul (untouched) |
|---|---|---|---|
| Heavy-rain taluka-days caught | 19 of 30 | 3 of 4 | **1 of 7** |
| Taluka warnings / false | 57 / 30 | 16 / 13 | 2 / 1 |
| District-days warned / came true / missed | 5 / 5 / 4 | 1 / 1 / 5 | 2 / 2 / 7 |
| AUC of EFI (0.5 = chance) | 0.75 | 0.74 | 0.63 |
| AUC of plain forecast rain (mm) | 0.75 | 0.70 | 0.71 |

AUC = how often a heavy-rain taluka-day (±1 day) gets a higher value than another one, with no cut-off.
Taluka-days from the same storm are not independent, so treat small differences as noise.

- **It mostly missed.** "The forecast knows when, not where" (section 3) holds for the big August and late
  September spells. For the smaller June–July events it mostly did not know *when* either.
- **A lower cut-off does not help.** Exploratory only: EFI ≥ 0.4 catches 2 of 7 with 31 warnings.
- **Few false warnings, for a weak reason:** almost nothing was flagged.
- **District hits are lenient.** On 22 Jul Kinwat was flagged; Nanded taluka got the rain, Kinwat 5 mm.
- **The fixed 64.5 mm rule is a weak rival.** Plain forecast rain ranks days about as well as the EFI. The EFI
  wins against 64.5 mm because it corrects for the model being too dry. A bias-corrected millimetre rule would
  do that too. It has since been built: the EFI is not shown to beat it. See [corrected_mm_rule.md](corrected_mm_rule.md).

## Update, 30 Dec 2026: 2021–24

On four more monsoons ([hindcast_2021_24.md](hindcast_2021_24.md)) two statements above do not hold:

- **"District false alarms are rare" was a 2025 result.** In 2021–24 only 13 of 36 day-1 district warnings came true, and 71 event
  days were missed. So false alarms are also about *whether*, not only *where*.
- **The EFI is not the best trigger.** GEFS's plain mean rain ranks heavy-rain days better.

## Update, 31 Dec 2026: forecast rain sets the colours

See [rain_colour_rule.md](rain_colour_rule.md). On 2021–24, day 1, false warnings fell from 75 % to 62 % while catching 118 instead of 77 of 194.
On 2025 there was no gain. The district summary now says "possible", not "likely".
