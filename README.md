# VAYU-DRISHTI (Seva First, Maharashtra prototype)

Post-processing layer on ensemble rain forecasts (NOAA GEFS now, NCMRWF NEPS-G planned): proposes IMD colours per
taluka from the forecast rain amount, shows how unusual it is for the season (EFI), gives reasons in English and Marathi,
and exports forecaster-approved alerts as CAP 1.2. The colour rule and its scores: [docs/rain_colour_rule.md](docs/rain_colour_rule.md). Plan and design: [KICKOFF.md](KICKOFF.md). What is
feasible with laptops and free data: [reports/VAYU DRISHTI feasibility options.md](reports/VAYU%20DRISHTI%20feasibility%20options.md).

## Setup (laptop, no GPU)

```bash
uv sync --extra dev
uv run vayu boundaries                     # Nanded's 16 talukas from OpenStreetMap -> data/boundaries/
uv run vayu obs-rain --start 2025-06-01 --end 2025-09-30   # IMD real-time rain (provisional) per taluka
uv run pytest
uv run vayu replay --event monsoon_2025_aug   # rain, EFI + taluka proposals for every August run
uv run vayu replay --event monsoon_2025_sep_gefs   # September (~20 s)
uv run vayu replay --event monsoon_2025_junjul_gefs   # June-July (~40 s)
uv run vayu obs-years                      # IMD final rain 2021-2024 per taluka (~100 MB, stays in data/)
uv run vayu corrected-mm                   # bias-corrected mm rule vs the EFI on all three (~11 s)
for y in 2021 2022 2023 2024; do uv run vayu replay --event monsoon_${y}_gefs; done   # ~2 min in total, year held out
uv run vayu hindcast                       # EFI vs mm rules on 2021-2024
uv run vayu rain-rule                      # choose + test the rain cut-offs behind the colours (~15 s)
uv run python dashboard/build_demo_data.py    # refresh the hosted app's data bundle (dashboard/demo_data/)
uv run vayu live                           # newest GEFS run: next 10 days for every taluka (~30 s)
uv run streamlit run dashboard/app.py      # live forecast, Jun-Sep 2025 replays, IMD observations, approval -> CAP
```

Need TempestExtremes (rain-system tracking)? Use conda/micromamba instead: see `environment.yml`.

## Data accounts (each teammate creates their own)

| What | Sign up | Then |
|---|---|---|
| TIGGE (NCMRWF NEPS-G forecasts) | ECMWF Data Store (https://ecds.ecmwf.int) account, accept the TIGGE licence | put `url:` and `key:` from your ECDS profile in `~/.ecdsapirc` (or set `ECDS_URL` / `ECDS_KEY`) |
| ERA5 | Copernicus CDS account, accept the ERA5 licence | `~/.cdsapirc` |
| IMERG | NASA Earthdata login | `~/.netrc` |
| IMDAA | NCMRWF RDS portal registration | manual download |

Never commit credentials or anything under `data/`. NCMRWF/IMD data in TIGGE are CC BY-NC 4.0
(non-commercial, acknowledge NCMRWF); taluka boundaries from OpenStreetMap are ODbL (show attribution).

## First real run (September 2025 floods)

NCMRWF has **no August 2025** in TIGGE (also ~17 May–18 Jun 2025 and 24 Oct 2025–30 Sep 2026); fetch
skips those dates. The August Mukhed cloudburst needs NOAA GEFS, which is not built yet.

```bash
uv run vayu fetch --date 2025-09-19 --dry-run   # print the ECDS requests first
uv run vayu fetch --date 2025-09-19             # one test date: queued at ECDS, can take a while
uv run vayu inspect --file data/raw/ncmrwf/00/tp/2025-09_d19-19_pf.grib   # CHECK member numbers, grid, steps
uv run vayu convert --date 2025-09-19           # GRIB -> data/zarr/ncmrwf/2025-09-19.zarr
uv run vayu event --name monsoon_2025_sep       # all init dates 10–22 Sep, batched per month
uv run vayu climate --date 2025-09-19 --dry-run # model-climate runs (2020–2024, ±15 days) to fetch
uv run vayu demo-cap                            # sample CAP 1.2 file (synthetic)
```

August 2025 uses NOAA GEFS instead (public, CC BY 4.0, attribute "NOAA GEFS via dynamical.org"):

```bash
uv run vayu event --name monsoon_2025_aug                 # 22 runs -> data/zarr/gefs/<date>.zarr
uv run vayu climate --date 2025-08-28 --source gefs       # GEFS 2021-2024 runs for its model climate
```

Never score a GEFS forecast against NCMRWF's climate, or the other way round.

Before the bulk climate download, use `inspect` on the first file to confirm: the perturbed members
(metadata says 11 + control; ECDS cost estimate implies 13 per field), the grid (expected native
0.18° lon × 0.12° lat), and that `level_type: single_level` in the config was accepted. If ECDS rejects
a request, open the TIGGE download form, pick the same options, click "Show API request", and copy the
exact values into `configs/maharashtra.yaml`.

## Layout

```
configs/      area, events, TIGGE params, IMD thresholds, colour rules
vayu/ingest   ECDS TIGGE requests, GRIB -> Zarr (daily rain24, tmax per member)
vayu/climate  model-climate date windows and quantiles
vayu/detect   EFI, SOT
vayu/track    TempestExtremes wrapper (step 6)
vayu/sharpen  bicubic + hard rain conservation (U-Net later)
vayu/boundaries.py  OSM taluka builder + validation (ODbL)
vayu/live.py  newest GEFS run -> 10-day proposals
vayu/alert    IMD rules, taluka aggregation, EN/MR reasons, CAP 1.2
vayu/verify   POD/FAR, FSS, CRPS, Brier
dashboard/    Streamlit forecaster review
```

## Status

| Piece | State |
|---|---|
| EFI/SOT, climate windows, IMD rain/heat rules, colour proposals, reasons, CAP 1.2, conservation, scores | implemented + unit tests |
| ECDS fetch, GRIB -> Zarr | written and tested on synthetic GRIB; **not yet run against real ECDS data** |
| Dashboard | Hosted at https://vayu-drishti-nanded.streamlit.app (redeploys on push; reads `dashboard/demo_data/`). August replay, September and June–July tests: forecast-rain and EFI maps, taluka proposals (EN/MR), IMD observed rain, approve -> CAP zip, event timeline, verification tab. Synthetic mode kept for testing |
| **Live forecast** (31 Dec 2026) | `vayu live` and the dashboard's first option: the newest complete GEFS run, 10 days, same colour rule. Runs appear at about 12:15 IST, so the first full day ahead is forecast day 2. Identical to the replays on all 115 runs of 2025. No EFI, no live scores yet; outside June–September the cut-offs are untested. Details: [docs/live_mode.md](docs/live_mode.md) |
| Taluka boundaries | `vayu boundaries`: 16 Nanded talukas from OSM with Marathi names, validated against the Collector's list (100 % district coverage, no overlaps) |
| IMD rainfall (truth) | `vayu obs-rain`: Jun–Sep 2025 real-time 0.25° grid, all 122 days, area-weighted per taluka. **Provisional**; the IMD date convention is still to confirm |
| August 2025 replay (GEFS) | 23 GEFS runs (7–29 Aug) + 212 climate runs (2021–24) from dynamical.org. `vayu replay`: EFI/SOT vs GEFS's own climate (3,844 samples per cell). Day 1, ±1 day vs IMD: EFI proposals caught 19 of 30 heavy-rain taluka-days (FAR 0.53); fixed mm thresholds caught 0. Thresholds chosen on August itself |
| September 2025 test (GEFS) | 25 runs (5–29 Sep), August's EFI thresholds unchanged. IMD had only 4 heavy-rain taluka-days: EFI caught 3 (Kandhar, Loha, Nanded on 27 Sep, 1–4 days ahead), missed Mahur (11 Sep); fixed mm thresholds caught 0. Day 1 stayed green except 26 Sep, when all 16 talukas were coloured but only 3 got heavy rain (10 got ≥ 35.6 mm): FAR 0.81, too much area warned. Day-1 forecast vs IMD correlates best with IMD's *next* date (0.59 vs 0.32), as in August |
| June–July 2025 test (GEFS) | 67 runs (1 Jun–6 Aug), rules committed before download. **Weak:** EFI caught 1 of 7 heavy-rain taluka-days at day 1 (Mahur, 26 Jun), 0 beyond; fixed mm caught 0. 5 taluka warnings over days 1–3, 4 false. No cut-off fixes it (day-1 AUC 0.63 vs 0.75 in Aug, 0.74 in Sep) |
| All three, day 1 | 23 of 41 heavy-rain taluka-days caught; 75 warnings, 44 false. District level: 8 of 8 warnings came true, 16 of 24 event days missed. Runs for 30 Aug–4 Sep are not included. GEFS's plain rain amount ranks days about as well as the EFI (AUC 0.75 / 0.70 / 0.71) |
| **2021–24 test, the largest** | 488 runs, 194 heavy-rain taluka-days, each year held out, method committed before scoring. **GEFS's plain mean rain beats the EFI**: day-1 AUC 0.79 vs 0.72, EFI minus mean rain −0.065 (95 % interval −0.099 to −0.029). At equal warnings it caught 116 vs 77, false 142 vs 190. The EFI marks July down (heavy rain is normal in GEFS then), and July has 126 of the 194. EFI district warnings: 13 of 36 came true. So the colours were switched (next row). Details: [docs/hindcast_2021_24.md](docs/hindcast_2021_24.md) |
| **Colour rule: forecast rain** (31 Dec 2026) | Yellow from 32 / 25 / 23 mm of GEFS mean rain on days 1 / 2 / 3, orange from 44 / 33 / 29, no red (no case to learn from). Learned on 2021–24. Each year held out, day 1: caught 118 of 194 with 190 false (EFI: 77 with 190). On 2025, day 1, **no gain**: 19 of 41 with 42 false (EFI: 23 with 44), and 0 of 7 in June–July. The August, September and June–July rows here describe the old EFI rule. Details: [docs/rain_colour_rule.md](docs/rain_colour_rule.md) |
| **2026 test, method fixed before download** | 122 runs, a drought year, 14 heavy-rain taluka-days from one wet spell. **The old EFI rule did better:** day 1 both caught 14 of 14, false warnings 38 (forecast rain) against 21; day 2 caught 14 against 10, false 49 against 6. Too small to settle it, so the choice of rule is open again. Quoted success rates lowered to the 2021–26 figures. All six seasons, day 1: forecast rain 151 of 249 with 270 false, EFI 114 with 255. Details: [docs/test_2026.md](docs/test_2026.md) |
| Bias-corrected mm rule (2025) | `vayu corrected-mm`: GEFS rain corrected for its dryness with IMD's 2021–24 rain (46 mm in GEFS stands for 64.5 mm), method committed before scoring. On the two tests, day 1, it and the EFI each caught 4 of 11; false warnings 44 vs 14 for the EFI, mostly one wet spell (22–26 Jul). Day-1 AUC over all three periods: EFI 0.81, corrected 0.71 (difference +0.10, 95 % interval −0.01 to +0.20), plain mean rain 0.82: **the EFI is not shown to rank days better**. Details: [docs/corrected_mm_rule.md](docs/corrected_mm_rule.md) |
| False alarms | Thresholds, mean-vs-max EFI, SOT, member shares above the model's 90th/99th percentile, and run-to-run agreement were each chosen on one month and scored on the other: none cut September's false alarms without losing August's hits. Taluka false alarms are about *where*: at district level, 17 warnings over days 1–3 had 2 false alarms (misses are the weak point). Added a district summary ("heavy rain possible at a few places; can't pinpoint which talukas") and district-level verification. Details: [docs/false_alarms.md](docs/false_alarms.md) |
| TempestExtremes tracking, U-Net downscaler, verification report | to do |
