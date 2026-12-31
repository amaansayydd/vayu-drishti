# The colour rule now runs on forecast rain (31 Dec 2026)

> **Update after the 2026 test:** in 2026 the EFI rule did better than forecast rain one and two days ahead, so the choice of rule is open
> again. The cut-offs below still set the colours. The success rates were lowered to the 2021–26 figures. See [test_2026.md](test_2026.md).

On 2021–24, GEFS's plain mean rain picked out heavy-rain days better than the EFI ([hindcast_2021_24.md](hindcast_2021_24.md)).
So the forecast **amount** now sets the colour, and the EFI is shown beside it as "how unusual is this for the season".

## The rule

A taluka's amount is the average of the GEFS ensemble-mean rain over its cells.

| Forecast day | Yellow | Orange |
|---|---|---|
| 1 | ≥ 32 mm | ≥ 44 mm |
| 2 | ≥ 25 mm | ≥ 33 mm |
| 3 | ≥ 23 mm | ≥ 29 mm |
| 4–10 | ≥ 23 mm | not proposed |

- The cut-offs are far below IMD's 64.5 mm because GEFS is too dry at 25 km. They fit GEFS only. NCMRWF needs its own; until then it
  keeps the EFI rule.
- **Red is not proposed.** No Nanded taluka averaged 204.5 mm or more in 2021–24, so there is nothing to set it from.
- IMD's fixed thresholds (half the members ≥ 64.5 / 115.6 / 204.5 mm) still apply on top. With GEFS they almost never fire; they are
  there for finer models, and are the only way to red.
- Each proposal says how often proposals like it came true. The CAP alert uses that share for its certainty, not member agreement.

## How the cut-offs were chosen (2021–24 only)

`uv run vayu rain-rule`. June–September 2021–24, 488 runs, 194 heavy-rain taluka-days, IMD's final rain, ±1 day.

- **Yellow:** for each of days 1–3, the whole mm with the best CSI (true warnings / (warnings + missed heavy taluka-days)).
- **Orange:** the amount GEFS reaches as often as very heavy rain (≥ 115.6 mm) happens nearby.
- **After day 3:** day 3's yellow cut-off carried on. Forecast averages shrink with lead time, so warnings fade out.

Yellow was first tried with orange's method ("warn as often as it happens": 27, 23, 21 mm). It over-warned (68 % of day-1 warnings false),
so CSI was used. That choice was made on 2021–24, before looking at 2025.

**Each year held out** (its cut-offs come from the other three):

| Forecast day | Caught of 194 | Warnings | False | CSI | EFI rule: caught / warnings / false / CSI |
|---|---|---|---|---|---|
| 1 | 118 | 307 | 190 (62 %) | 0.31 | 77 / 255 / 190 (75 %) / 0.18 |
| 2 | 111 | 276 | 163 (59 %) | 0.31 | 63 / 115 / 56 (49 %) / 0.24 |
| 3 | 113 | 385 | 258 (67 %) | 0.27 | 27 / 128 / 93 (73 %) / 0.12 |

After day 3, 75–86 % of warnings were false: treat them as an early look, not a warning.

**Orange is weak.** With each year held out, heavy rain followed 47 %, 58 % and 42 % of orange proposals on days 1–3 (yellow: 34 %, 30 %, 29 %),
but **very** heavy rain followed only 14 %, 12 % and 8 %. The EFI's orange was no better (10 of 81 on day 1). Read orange as "the heaviest
forecasts, more likely to come true", not "very heavy rain".

## Check on 2025, fixed before scoring

The rule above is committed before it is run on any 2025 replay. To report, whatever it shows: day-1 caught, warnings and false for
August, September and June–July 2025, beside the EFI rule; the same at district level; days 2–3.

**Method committed in `ba95513`; result below.** This is not a blind test. Already known from 2025: plain mean rain ranks days about as well as the EFI (AUC 0.82 against 0.81), and a
28 mm cut-off gives about as many August warnings as the EFI. The 2025 season is also small (41 heavy-rain taluka-days against 194), so
it can expose a fault but cannot overturn 2021–24. The cut-offs will not be changed because of it.

## Result on 2025

**One day ahead, the new rule did no better than the old one on 2025.** It caught 4 fewer, with 2 fewer false warnings.

| Day 1 | Heavy-rain taluka-days | Forecast rain: caught / warnings / false | EFI: caught / warnings / false |
|---|---|---|---|
| August | 30 | 16 / 32 / 16 | 19 / 57 / 30 |
| September | 4 | 3 / 11 / 8 | 3 / 16 / 13 |
| June–July | 7 | **0 / 18 / 18** | 1 / 2 / 1 |
| All 2025 | 41 | 19 / 61 / 42 | 23 / 75 / 44 |
| **2021–24, each year held out** | 194 | **118 / 307 / 190** | 77 / 255 / 190 |

- **Days 2 and 3, all 2025:** forecast rain caught 19 and 12 (103 and 86 false); the EFI 13 and 8 (43 and 22 false). More caught, at
  the price of many more false warnings.
- **District, day 1, 2025:** 7 of 8 warnings came true, 17 event days missed (EFI: 8 of 8, 16 missed). On 2021–24: 20 of 37 came true,
  64 missed (EFI: 13 of 36, 71 missed; the rain cut-offs were learned on those same years).
- **June–July** is the weak spot. 14 of the 18 false warnings were on 25 July; the heavy rain has IMD's date 27 July, just outside ±1 day.
  Two days ahead the rule caught 4 of 7, with 30 false.
- **August** flatters the EFI, whose cut-offs were chosen on that month.

**Decision:** keep forecast rain. 2021–24 has almost five times as many cases and each year was held out. But the gain is not proven on every
season, and about 6 in 10 day-1 warnings are false. A forecaster has to check each one.

**Checks:** replaying all seven periods gave the old EFI colours back exactly (`colour_efi`), with the same EFI and rain values; `vayu hindcast`
and `vayu corrected-mm` print the same results as before; the cut-offs were found again by a separate script.
