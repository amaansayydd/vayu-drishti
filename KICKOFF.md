# VAYU-DRISHTI — prototype kickoff brief

Compiled 18 Dec 2026 from the claude.ai chat "Rebuilding SIH 2026 idea deck for extreme weather tracking" and its two docs:
- SIH pitch pack (SIH26078, team Masti Sense): https://claude.ai/artifact/2ZVz6voUB7jTpCn9W4N46x
- Seva First application pack (team Vimarsha): https://claude.ai/artifact/KrRP2nQxajCDXxNnY4gWTK

Anything marked **UNVERIFIED** was flagged as unconfirmed in the chat. Check it before relying on it.

---

## 0. Decisions so far (18 Dec 2026) — these override anything below

| Decision | Choice | What it changes |
|---|---|---|
| Target | **Seva First Innovation Challenge (Maharashtra), team Vimarsha** | Maharashtra crop, Nanded pilot district, 2025 monsoon replay, taluka-level alerts in Marathi and English |
| Compute | **Laptops only (CPU)** | No diffusion model in the prototype. See "Laptop plan" below |
| Dashboard | **Streamlit** | Python only, with `streamlit-folium` or `pydeck` for the maps. No separate FastAPI/React app needed yet |

### Laptop plan
- **Crop to Maharashtra on the server**, roughly 15.5–22.5°N, 72.5–81°E, when requesting TIGGE data.
  - At about 12 km this is around 60 × 75 grid cells.
  - Two fields (rain and Tmax) × 23 members × 41 steps comes to **about 35 MB per run**. This is our own estimate; measure it on the first download.
  - A ±15-day model climate over 2018–2024 is about 217 runs, or **about 7–8 GB**, which is fine on a laptop.
- **Hazards:** heavy rain and floods first, then heatwave. Rain-system tracking stays. Cyclone tracking is out of scope, because Maharashtra's 2025 losses were monsoon rain.
- **TempestExtremes runs on a CPU**, so it stays.
- **SHARPEN on a laptop** means the baselines only: bicubic interpolation and quantile mapping, plus an optional *tiny* U-Net with a hard rain-conservation layer, trained on CPU over the Maharashtra crop.
  - The diffusion downscaler becomes "future work, needs a GPU". This matches the deck's rule that AI stays in only if it wins.
- **Marathi and English reasons** come from fixed templates filled with numbers, for example "{n}/23 सदस्य…". No language model is involved, so the output stays deterministic and checkable.
- **Verification:** IMD gridded rain and Tmax (via `imdlib`) and IMERG.
  - Mahavedh station data is probably not public, so ask for it but don't wait on it.
  - Check against IMD's district warnings and the published loss reports (Aug 2025: 14.36 lakh ha across 29 districts; Nanded worst hit).
- **Taluka boundaries:** Census 2011 sub-district shapefiles (for example from DataMeet). Check the licence.

### Corrections from the feasibility research (18 Dec 2026) — these override sections 1–9 below

Full details and sources: [reports/VAYU DRISHTI feasibility options.md](reports/VAYU%20DRISHTI%20feasibility%20options.md).

- **TIGGE access moved.** The ecmwf-api-client (Web API) route closed on 27 May 2026. TIGGE now comes from the ECMWF Data Store (ECDS, `tigge-forecasts`) via `cdsapi`, with `origin: ncmrwf`. There are no `grid` or `number` keys; the native grid is 0.18° lon × 0.12° lat.
- **NCMRWF has gaps in 2025.** There is no August 2025, nothing from about 17 May to 18 Jun 2025, and nothing from 24 Oct 2025 to 30 Sep 2026.
  - **Main replay:** the 19–22 Sep 2025 Marathwada floods.
  - **August Mukhed cloudburst (16–18 Aug):** needs NOAA GEFS via dynamical.org, scored against GEFS's own climate. Not built yet.
- **Model climate:** NEPS-G v3, 2020–2024. It is the same model version as the 2025 forecasts (11 Jun 2020 – 23 Oct 2025). Rain, Tmax, MSLP and 10 m wind are present in every year.
- **Members:**
  - NCMRWF stops at +240 h, so the lagged 12 UTC members can't cover day 10. Day 10 has only the 00 UTC members.
  - The member count isn't confirmed: the metadata says 11 + control, the ECDS cost estimate implies 13. Check with `vayu inspect` on the first file.
- **Licences:** NCMRWF and IMD data in TIGGE are CC BY-NC 4.0 (non-commercial). ECMWF and NCEP data are CC BY 4.0. A paid government work order may count as commercial use. TIGGE's 48 h delay also rules it out for a live 2027 pilot.
- **Boundaries:** use OpenStreetMap, which has all 16 Nanded talukas with Marathi names (ODbL). Cross-check against geoBoundaries ADM3. Avoid GADM (only 8 talukas, misspelt, no redistribution). DataMeet's `maps` repo has no taluka layer.
- **Ground truth:**
  - IMD final gridded data for 2025 isn't out yet. Use `imdlib` real-time data, labelled as provisional, plus IMERG Final.
  - Maharashtra's Maharain (Mahavedh) network has 2,335 stations at revenue-circle level, with no bulk download. Hand-collect readings for the key event days.
  - There is no public archive of IMD's 2025 district warnings. Reconstruct it from IMD's daily press-release PDFs and news reports.
- **IMD rainfall check (18 Dec):** IMD's real-time provisional grid for Jun–Sep 2025 shows that Nanded's heaviest rain fell in **August**: 15–18 Aug, and 28–29 Aug, when the district averaged 125 mm and Loha 201 mm. The 19–22 Sep "Marathwada floods" were modest in Nanded, with no taluka above about 51 mm/day; the bigger September days there were 27–28 Sep.
  - **Effect on the plan:** the GEFS August replay matters more than expected. The NCMRWF September window is now 12–27 Sep.
- **GEFS ingest built (18 Dec):** this covers August 2025.
  - **Source:** dynamical.org GEFS v12 (31 members, 0.25°, CC BY 4.0, no login), downloaded straight to the same Zarr layout as NCMRWF.
  - **Python:** reading it needs icechunk 2, so the project moved to Python 3.12.
  - **First check:** the 27 Aug run forecast a 23 mm Nanded-box average for 28 Aug, against IMD's 65 mm. Raw GEFS amounts undershoot; whether the EFI still flags the event depends on the GEFS model climate.
- **Mithuna-ENS (MFS-ENS)** is 22 + 1 members in TIGGE (since 1 Oct 2026), not 44.
- **Competition:** this is the Seva First **Maharashtra Zone** edition, which has 10 sectors. Submissions closed on 30 Nov 2026. Winners get a government work order of up to ₹10 lakh. The finale includes live demos.

---

## 1. What we are building, in one paragraph

VAYU-DRISHTI is a **post-processing layer** that sits on top of NCMRWF's existing NEPS-G ensemble forecast: 23 members, 12 km resolution, a 10-day horizon, run daily at 00 UTC. It runs **no new weather model**. After each forecast it does five things:

1. **Detect** weather that is unusual for that place, lead time and season, by scoring the forecast against the model's own climate (EFI/SOT).
2. **Track** heatwaves, heavy-rain systems and cyclones as objects across all 23 members.
3. **Sharpen** rainfall to 5 km probability maps, but only inside the threat boxes.
4. **Aggregate** the results to districts and talukas, then propose IMD's Green, Yellow, Orange or Red colour, each with a plain-language reason.
5. **Hand off** every proposal to an IMD forecaster for review. Approved alerts are exported as **CAP 1.2 XML**, the format SACHET uses.

Ground rule from the chat: every AI component stays in only if it beats a named simple baseline on held-out years.

## 2. The two framings — pick one for the prototype (see Questions)

| | SIH26078 (Masti Sense) | Seva First, Maharashtra (Vimarsha) |
|---|---|---|
| Area | India (crop 0–40°N, 60–100°E) | Maharashtra, with Nanded as the pilot district |
| Demo events | Cyclone Amphan (May 2020) and the 2024 heatwave | The 2025 monsoon (Aug–Sep 2025 floods; Nanded worst hit) |
| Output units | Districts, blocks and subdivisions | Talukas and districts |
| Alert language | English | Marathi and English |
| Check results against | IMD best tracks, IMERG, IMD grids | IMD records and Mahavedh state weather stations (~2,065) |
| Stated plan | Working demo within the 36-hour hackathon | 2025 replay by Jan 2027, then a prototype and dashboard by Apr 2027, then a Nanded shadow pilot in the Jun–Sep 2027 monsoon |

The core code is the same for both. The differences are the area crop, the event dates, the boundary layer and the alert text.

## 3. Pipeline modules (what to code)

```
INGEST ──► DETECT ──► TRACK ──► SHARPEN ──► ALERT ──► REVIEW UI ──► CAP 1.2 export
 NEPS-G     EFI/SOT    Tempest-    conservation   IMD rules +     forecaster
 GRIB2      vs model   Extremes    -constrained   district/taluka approves /
 (TIGGE)    climate    (GNN =      downscaler     aggregation     edits
                       stretch)    (threat boxes)
```

### 3.1 INGEST
- **Source:** TIGGE NEPS-G (NCMRWF; the TIGGE origin code is "dems"), GRIB2, decoded with `cfgrib`/ecCodes into xarray, then stored as **Zarr**.
- **Fields needed:** total precipitation, 2 m Tmax, MSLP, 10 m wind, and pressure-level winds and humidity (for the tracker).
- **Member set:** the 23 members exactly as NCMRWF issues them. That is the control plus 11 perturbed members from 00 UTC, plus 11 perturbed members lagged from the previous day's 12 UTC run. Weight the members equally.
- **Crop:** cropping to India cuts one run from about 59 GB to about 1.5 GB (the chat's own estimate).
- **Design:** keep the model-specific code in one adapter. When Mithuna-ENS (20 km, 44 members) replaces NEPS-G, only the adapter, the model climate and the downscaler's input scale change.

### 3.2 DETECT — EFI and SOT against the *model's own* climate
- **Model climate:** for each location, lead time and calendar date, pool NEPS-G archive runs within ±15 days, from 2018 onward.
  - **Split the climate at model upgrades.** NEPS-G physics changed on 11 Jun 2020, GA6.2 → GA7.2 (**UNVERIFIED**).
  - **Exclude the target event ±15 days** from the climate.
  - Report the sample size, and flag EFI as low-confidence where samples are thin. Amphan is the main case.
- **Do not** quantile-map to IMDAA before computing EFI, and **do not** use ERA5 as the climate. Both would make the model's own biases show up as extremes.
- **EFI (ECMWF definition):** `EFI = (2/π) ∫₀¹ (p − F_f(p)) / √(p(1−p)) dp`, where `F_f(p)` is the fraction of ensemble members below the model-climate quantile `p`.
- **SOT:** `SOT = (Q_f(90) − Q_c(99)) / (Q_c(99) − Q_c(90))`, where `Q_f` is a forecast quantile and `Q_c` a climate quantile. ECMWF uses this upper-tail form.
- **Lead time:** report skill for each lead day. EFI is most useful around days 2–7 and fades beyond that.

### 3.3 TRACK
- **Production tracker:** TempestExtremes (C++, installed through conda-forge). Run it per member to get cyclone tracks, heat domes and rain-system objects.
- **Ensemble view:** combine the member tracks into object and strike probabilities.
- **Stretch goal:** a GNN tracker, shown only alongside its ablation and only if it beats TempestExtremes. Train cyclone labels on IMD best tracks, and heat/rain labels on TempestExtremes run over IMDAA/ERA5 (weak labels).
- **Bar to beat:** NEPS-G's published track error is about 250 km (2019) and about 220 km (2020) at 120 h (MAUSAM).

### 3.4 SHARPEN — rainfall downscaling from 12 km to 5 km
- **Scope:** runs only inside threat boxes.
- **Model:** CorrDiff-style diffusion with **hard conservation and non-negativity layers** (Harder et al. 2023). Each fine field must average back to its 12 km input, so the model can move rain within a cell but cannot create or remove it.
- **Training:**
  - **Hackathon/prototype:** a proxy task from ERA5 to IMDAA.
  - **Production:** NEPS-R as the teacher, available up to 75 h and only on request from NCMRWF.
- **Spread:** combine the 23 members with several diffusion samples per member. Check spread–skill against NEPS-R and observations, then rescale if the spread is off. Use a tail-weighted loss and oversample extreme cases.
- **Claims:** probabilities only, never pinpoint values. Verify with FSS at 10–50 km against IMERG and IMD grids.
- **Baselines to beat:** raw NEPS-G, bicubic interpolation, quantile mapping (QM), a U-Net, and NCMRWF's GAN.
- **Safety flags:**
  - Show the 12 km and 5 km maps side by side.
  - Flag heavy rain that has no resolved moisture-flux convergence beneath it.

### 3.5 ALERT
- **Colours:** IMD Green, Yellow, Orange and Red for each district, block or taluka. The 5 km grid is aggregated; it never alerts per grid cell.
- **Heatwave rule, applied inside each member:**
  - Tmax ≥ 40 °C on the plains, ≥ 37 °C on the coast, or ≥ 30 °C in the hills, plus the departure criteria.
  - The condition must hold at two or more stations in a subdivision on two consecutive days.
  - The subdivision's probability is the fraction of members that meet the rule.
- **Thresholds:** IMD forecasters set the probability thresholds from reliability and ROC curves.
- **Reasons:** every proposal carries a short explanation, for example "EFI 0.8 for 3-day rain; 17/23 members track a system over Nanded on day 4". For Seva First, give this in Marathi and English.

### 3.6 REVIEW UI and CAP export
- **Dashboard:** a map with district and taluka colours, the EFI/SOT layers, track cones and the 12 km vs 5 km rain maps. A forecaster can approve, edit or reject each proposal.
- **Export:** only approved alerts are exported, as CAP 1.2 XML. Validate them against the OASIS CAP 1.2 schema. The chat claims CAP 1.2 *compatibility* only, not live SACHET integration.

## 4. Data sources and accounts

| Data | Use | Where | Access |
|---|---|---|---|
| TIGGE NEPS-G | Main forecast input and model climate | ECMWF TIGGE (MARS / `ecmwf-api-client`) | ECMWF account and TIGGE licence; research and non-commercial use only |
| ERA5 | Proxy downscaler input | Copernicus CDS (`cdsapi`) | CDS account and licence |
| IMDAA | Downscaler target, weak labels | rds.ncmrwf.gov.in | NCMRWF registration |
| IMERG (~0.1°) | Rain verification | NASA GES DISC | Earthdata login |
| IMD gridded rain and temperature | Verification, heatwave stations | IMD Pune (the `imdlib` package) | Free |
| IMD best tracks | Cyclone verification and labels | RSMC New Delhi | Free download |
| NEPS-R | Production downscaler teacher (≤75 h) | NCMRWF | Formal request |
| District and taluka boundaries | Aggregation | Survey of India / DataMeet / GADM | Free; check the licence |
| Mahavedh AWS (Seva First) | Station verification in Maharashtra | Maharashtra govt | Ask the state |

Open risk carried over from the chat (**UNVERIFIED**): it isn't yet confirmed that TIGGE's NCMRWF archive has MSLP, 10 m wind, 2 m Tmax and pressure-level wind and humidity for May 2020 and May 2024. **Check the MARS catalogue before anything else.** If a field is missing, the tracker or heatwave demo has to change.

## 5. Suggested tech stack

- **Language and environment:** Python 3.11, with conda/mamba as the environment manager (needed for ecCodes and TempestExtremes).
- **Data:** `xarray`, `dask`, `cfgrib`, `zarr`, `numpy`, `scipy`.
- **Geo:** `geopandas`, `regionmask`, `shapely`.
- **Tracking:** TempestExtremes (`tempest-extremes` on conda-forge).
- **ML:** PyTorch for the downscaler. The GNN option uses PyTorch Geometric.
- **Verification:** `xskillscore` or `properscoring` (CRPS, reliability, ROC), plus a custom FSS and track-error (DPE) function.
- **Backend:** FastAPI, serving Zarr and COG tiles and the alert JSON.
- **Frontend:** either Streamlit (fastest to demo) or React with MapLibre GL (closer to a real product). See the Questions section.
- **CAP:** `lxml`, plus validation against the CAP 1.2 XSD.
- **Storage:** Zarr on local disk for the prototype. PostGIS is optional later.
- **Orchestration:** a CLI (`python -m vayu run --date 2020-05-18`) is enough for replays.

## 6. Proposed repo layout

```
BhuSetu/
├─ KICKOFF.md                ← this file
├─ environment.yml
├─ configs/                  area crops, events, thresholds, field lists
├─ vayu/
│  ├─ ingest/                TIGGE fetch + GRIB→Zarr adapter (model-specific)
│  ├─ climate/               model-climate builder (±15 d window, upgrade splits)
│  ├─ detect/                EFI, SOT
│  ├─ track/                 TempestExtremes wrapper, ensemble object probabilities
│  ├─ sharpen/               baselines + constrained diffusion downscaler
│  ├─ alert/                 IMD rules, aggregation, reasons (EN/MR), CAP 1.2
│  ├─ verify/                CRPS, POD/FAR, DPE, FSS, reliability/ROC
│  └─ api/                   FastAPI app
├─ dashboard/                UI
├─ notebooks/                exploration only
├─ data/                     (git-ignored) raw/, zarr/, climate/, outputs/
└─ tests/
```

## 7. Build order (risk first)

0. **Before any code:** create the data accounts (ECMWF, CDS, Earthdata, IMDAA). Confirm the TIGGE NCMRWF field list for the demo dates. Pick a framing.
1. **Ingest:** fetch one NEPS-G run for a demo date, convert GRIB to Zarr, crop it, and plot it. Measure the size and time.
2. **Model climate:** bulk-download the archive for the ±15-day windows in 2018–2024, for precipitation and Tmax first. This is the biggest download. Estimate the GB before starting.
3. **EFI/SOT maps** for the demo events. Sanity-check them against what actually happened.
4. **Alert engine:** IMD rules, district/taluka aggregation, colour proposals with reasons, and CAP 1.2 export. This gives a complete end-to-end path with no AI yet.
5. **Dashboard:** the map, the proposals, and approve/reject, then the CAP download.
6. **Tracking:** TempestExtremes per member, then ensemble probabilities, then DPE against IMD best tracks.
7. **Sharpen:** baselines first (bicubic, QM), then the constrained downscaler on the ERA5→IMDAA proxy, with a live conservation check.
8. **Verification report:** POD/FAR, CRPS, FSS and reliability, per lead day, against the raw NEPS-G baseline. Time every step, since runtime is listed as "to be measured".
9. **Stretch:** the GNN tracker with its ablation.

Steps 1–5 give a credible demo without any ML. Steps 6–8 add the novelty.

## 8. Metrics we have promised

- **Main claim:** fewer false alarms than raw NEPS-G at the same hit rate.
- **Warned area:** smaller warned area per verified event.
- **Track error (DPE):** compared with IMD best tracks. The bar is about 220–250 km at 120 h.
- **Skill per lead day:** CRPS for the ensemble, FSS at 10–50 km for rain, reliability and ROC for thresholds.
- **Runtime:** minutes per cycle on one GPU node. Measure it; don't assume it.
- **Cost:** the deck uses ₹2 lakh per district per year as a *ceiling*. The chat suggests a lean figure of about ₹50k, which the runtime measurement would confirm or not.

## 9. Things we must not claim (carried over from the deck review)

- No "saves lives", no "more accurate" until the replay proves it, and no "first EFI for India". IITM already shows a GEFS precipitation EFI.
- No runtime numbers until we have measured them.
- No per-cell heatwave alerts and no pinpoint rainfall values.
- Data is research-licensed (non-commercial). The code can be open source; the data can't be redistributed.
