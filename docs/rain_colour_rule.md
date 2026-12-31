# The colour rule now runs on forecast rain (31 Dec 2026)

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

This is not a blind test. Already known from 2025: plain mean rain ranks days about as well as the EFI (AUC 0.82 against 0.81), and a
28 mm cut-off gives about as many August warnings as the EFI. The 2025 season is also small (41 heavy-rain taluka-days against 194), so
it can expose a fault but cannot overturn 2021–24. The cut-offs will not be changed because of it.
