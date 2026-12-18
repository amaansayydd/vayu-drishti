# Free ensemble forecast archives for a 2025 Maharashtra monsoon replay (with a 2018-2024 model climate)

Research date: 18 Dec 2026. Area: Maharashtra box about 15.5-22.5N, 72.5-81E. Seasons: monsoon (Jun-Sep, plus May/Oct shoulders) 2018-2025.

Labels used below:
- **[VERIFIED-official]**: read on an official ECMWF, NOAA or AWS page, or from an official machine-readable file (ECDS constraints JSON, ECDS costing API, S3 bucket listing, the NCMRWF metadata spreadsheet on ECMWF Confluence).
- **[VERIFIED-3rd party]**: read on a non-official but primary page (for example dynamical.org, the Herbie source code, or papers).
- **[INFERRED]**: my own reasoning or estimate. Not checked against a source.

Method note: the ECDS "constraints" JSON lists every valid origin/date/variable/step combination that the ECDS TIGGE download form accepts. I downloaded it on 18 Dec 2026 (22,979 entries) and counted the available days per month for each centre. The file name contains a hash, so the URL changes when the file is regenerated. Get the current link from the `constraints` entry in https://ecds.ecmwf.int/api/catalogue/v1/collections/tigge-forecasts. I also queried the public ECDS costing endpoint, which needs no login.

---

## Q1. Does TIGGE archive NCMRWF NEPS-G? Origin code, dates, parameters, resolution, members, lagged runs

### Takeaway
Yes. TIGGE holds NCMRWF (MARS origin `dems`, ECDS name `ncmrwf`) from Aug 2017 onward. Both 00 and 12 UTC runs are there, with control and perturbed members, to +240 h at 6-hourly steps. Total precipitation, max/min 2 m T in the last 6 h, MSLP and 10 m winds are all archived. 2018-2024 is complete for May-Oct. **2025 has serious gaps: about 17 May to 16-18 June is missing, all of August 2025 is missing, and there is nothing from late Oct 2025 to 30 Sep 2026.** A 2025 replay on NCMRWF alone is therefore impossible for August. The same NEPS-G v3 model ran unchanged from 11 Jun 2020 to 23 Oct 2025, so 2020-2024 makes a consistent model climate for the parts of 2025 that are available.

### Cited Findings
- The TIGGE Models table lists "NCMRWF (dems)", forecast range d 0-10, model grid 0.117° x 0.175° (ACG, N1024), ~13 km, latest configuration "22+1" members, control flagged "cf", runs 0/12 UTC. [VERIFIED-official] — [ECMWF TIGGE Models](https://confluence.ecmwf.int/display/TIGGE/Models)
- The same page says that since 1 Oct 2026 centres are moving to a new "TIGGE common resolution": 0.25° x 0.25° (1440 x 721) for surface fields and 0.5° for upper air. NCMRWF is marked as using it. [VERIFIED-official] — [TIGGE Models](https://confluence.ecmwf.int/display/TIGGE/Models)
- Model upgrades log: from 0 UTC on 2026-10-01, NCMRWF moved to the TIGGE common resolution. On 11-06-2020 came the "NEPS-G upgrade to version 3" (UM11.2, GA7.2 physics). [VERIFIED-official] — [TIGGE Model upgrades](https://confluence.ecmwf.int/spaces/TIGGE/pages/53523308/Model+upgrades)
- From the NCMRWF TIGGE metadata spreadsheet (TIGGE_metadata_DEMS.20261001.xlsx). Dates were converted from Excel serials. [VERIFIED-official]
  - **NEPS v1** (UM8.5, N400, 1 run/day at 00 UTC, 44 perturbed + control). First forecast in TIGGE 2017-08-01. Output grid 0.45° x 0.36°. Noted as having "fewer TIGGE parameters".
  - **NEPS v2** (UM10.8, N1024, ~12 km, 70 levels): implemented and first in TIGGE 2018-07-01. Runs at 00 and 12 UTC. **11 perturbed members + control per run.** Output grid "0.18° longitude by 0.12° latitude", T+0 to T+240 h every 6 h. Adds SST and soil-moisture perturbations.
  - **NEPS v3** (UM11.2): first in TIGGE 2020-06-11, **last in TIGGE 2025-10-23**. Same grid and member count as v2 (11 perturbed + control, 00/12 UTC).
  - **MFS-ENS v4** (Mithuna, coupled UM12.1/NEMO, ~20 km N640, 22 perturbed + control, 00/12 UTC, +240 h): implemented 2025-11-01, **first forecast in TIGGE 2026-10-01**. Output 0.25° surface / 0.5° upper air.
  - Data policy: "available for bona fide research purposes", and users must acknowledge NCMRWF.
  - Source: [TIGGE_metadata_DEMS.20261001.xlsx](https://confluence.ecmwf.int/download/attachments/40109876/TIGGE_metadata_DEMS.20261001.xlsx?version=1&modificationDate=1792150409232&api=v2)
- The operational NEPS-G 10-day product at 00 UTC has 23 members: 11 perturbed members from the 00 UTC cycle, 11 lagged members from the previous 12 UTC cycle, and the control. [VERIFIED-3rd party, peer-reviewed] — [Mamgain et al. 2020, Met. Apps](https://rmets.onlinelibrary.wiley.com/doi/abs/10.1002/met.1867); [NCMRWF slides (UCAR RAL)](https://ral.ucar.edu/sites/default/files/docs/2-5b1-ashu-mamgainpptx.pdf); [Shanker et al. 2022, lagged members](https://www.sciencedirect.com/science/article/abs/pii/S0169809522004379)
- The ECDS TIGGE form lists "NCMRWF (India)" and "IMD (India)" as origins. Single-level variables include "Total precipitation", "Maximum 2 m temperature in the last 6 hours", "Mean sea level pressure", and "10 m u/v-component of wind". Lead times run 0-384 h every 6 h. Forecast types are Control / Perturbed (all members) / High-resolution. **A "Sub-region extraction" (N/S/W/E) option exists.** [VERIFIED-official] — [ECDS TIGGE download tab](https://ecds.ecmwf.int/datasets/tigge-forecasts?tab=download)
- ECDS constraints, origin `ncmrwf` [VERIFIED-official]:
  - Years and months: 2017 Aug-Dec (00 UTC only); 2018-2024 all months with 00 and 12 UTC; 2025 Jan-Jul, Sep, Oct only; 2026 Oct-Dec only.
  - Single-level variables available in every year: total_precipitation, maximum_2_m_temperature_in_the_last_6_hours, minimum_2m..., mean_sea_level_pressure, 10_m_u/v, 2_m_temperature, 2_m_dewpoint, surface_pressure, total_cloud_cover, skin_temperature, soil_temperature, radiation/heat fluxes, orography, land_sea_mask. Pressure-level variables: gh, q, t, u, v.
  - Lead hours for total precipitation: 0-240, 41 steps every 6 h.
  - Day counts, total precipitation, perturbed, 00 UTC: **May-Oct are complete (31/30 days) every year 2018-2024.**
  - **2025, 00 UTC:** May 1-16 only; June 19-30 only (11 days, 28 June missing); July all 31; **August 0**; September all 30; October 24 days (1-27 with gaps).
  - **2025, 12 UTC:** June 17 and 19-30; July 30 days (26th missing); August 0; September 30.
  - Source: [ECDS TIGGE constraints JSON (18 Dec 2026)](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json)
- The mx2t6 (max 2 m T in last 6 h) day counts for NCMRWF match the total-precipitation counts exactly, gaps included. [VERIFIED-official] — same constraints file
- The ECDS public costing API, for one date / one step / one variable / "perturbed_forecast", returns a "size" cost of 13 for NCMRWF, 51 for ECMWF, 31 for NCEP and 21 for IMD. For ECMWF, NCEP and IMD this equals perturbed + control (50+1, 30+1, 20+1). [VERIFIED-official] — [ECDS costing endpoint](https://ecds.ecmwf.int/api/retrieve/v1/processes/tigge-forecasts/costing)
- TIGGE convention: the control is archived as type=cf, number=0. [VERIFIED-official] — [TIGGE Models footnote *2](https://confluence.ecmwf.int/display/TIGGE/Models)

### Inferences
- [INFERRED] **The parameter numbers the brief asked about map to ECDS variable names.** Param 228228 is `total_precipitation` and param 121 (mx2t6) is `maximum_2_m_temperature_in_the_last_6_hours`. Both are archived for NCMRWF for every year 2017-2026 that has data. TIGGE accumulations start from step 0 (ECDS overview), so a 24 h total is tp(t+24) minus tp(t).
- [INFERRED] **Lagged members: TIGGE archives the 12 UTC runs as separate base times.** The team can rebuild the operational 23-member 00 UTC ensemble: take 00 UTC (cf + 11 pf) plus the previous day's 12 UTC 11 pf, shifting their lead times by +12 h. TIGGE does not supply a ready-made "lagged" product.
- [INFERRED] **The member count has a small conflict.** The metadata says 11 perturbed + control, which gives 12 per run, but the ECDS costing counts 13 per field. Count the `number` keys in one downloaded GRIB before hard-coding 11 or 12.
- [INFERRED] **Practical gap for a 2025 replay.** About 17 May to 16 June 2025 is missing, which probably covers the early monsoon onset over Maharashtra. All of August 2025 is missing too. (From memory: IMD declared a very early onset over Mumbai in late May 2025. Verify this before citing it.) Any NCMRWF-based replay of these periods must fill in from another centre.
- [INFERRED] **The model climate is consistent with the 2025 system.** NEPS v3 ran from 2020-06-11 to 2025-10-23, so the 2020-2024 seasons (5 seasons, about 610 May-Oct dates x 2 runs) come from the same model version as the 2025 forecasts. 2018-2019 are v2 (same grid and member count, older physics).
- [INFERRED] **Archived resolution before Oct 2026 should be the 0.18° lon x 0.12° lat output grid.** The NEPS v2/v3 metadata says so. A Maharashtra box of 7° x 8.5° is then about 59 x 48 = about 2,800 grid points per field.

### Gaps
- I did not download a real NCMRWF GRIB (that needs an ECDS login and accepting the licence). Not yet confirmed: the exact grid of 2018-2025 fields as served by ECDS (native 0.18x0.12, or regridded on retrieval), the member numbering (1-11 or 1-12), and whether ECDS re-encodes the data.
- I could not tell whether the 2025 gaps are permanent (data never sent by NCMRWF) or still being backfilled. The TIGGE History page (https://apps.ecmwf.int/datasets/history/tigge-prod/) shows fields received per centre per day, but I did not scrape it.
- I could not confirm why NCMRWF and IMD both stop in late Oct 2025 and NCMRWF restarts only on 1 Oct 2026. The likely reason is the switch to MFS-ENS (implemented 2025-11-01, first in TIGGE 2026-10-01), but that is inferred.

---

## Q2. How is TIGGE accessed now (late 2026)? Account, licence, limits, queues, 48 h delay, non-commercial terms

### Takeaway
The old ECMWF Web API / `ecmwf-api-client` route for TIGGE **closed on 27 May 2026**. TIGGE is now served by the **ECMWF Data Store (ECDS, https://ecds.ecmwf.int)**, which opened on 21 Apr 2026. ECDS is a CDS-style web form plus a CDS-API (`cdsapi`-style) client. It needs a free account and acceptance of the TIGGE licence. It offers server-side sub-region extraction. Data are released with a 48 h delay. **NCMRWF and IMD data are CC BY-NC 4.0 (non-commercial)**; ECMWF and NCEP data are CC BY 4.0.

### Cited Findings
- The Public Datasets Service stopped for most datasets on 1 June 2023, and "For TIGGE and S2S the service was stopped on 27 May 2026. The access method for the S2S and TIGGE datasets was migrated to the new ECMWF Data Store (ECDS) opened on Tuesday, 9 UTC, 21 April 2026". The TIGGE row reads "WEB-API access closed on 27 May. Instead use https://ecds.ecmwf.int/". The page points to a "User guide for migration of S2S and TIGGE to ECDS" covering the move from WEB-API to CDS-API. [VERIFIED-official] — [Decommissioning of ECMWF Public Datasets Service (updated 16 Jul 2026)](https://confluence.ecmwf.int/display/DAC/Decommissioning+of+ECMWF+Public+Datasets+Service)
- The ecmwf-api-client README says "The ECMWF Public Datasets Service (TIGGE, S2S, ERA-Interim, and others) has been decommissioned… TIGGE and S2S to the ECMWF Data Store (ECDS)". The client now covers only IFS research experiments and MARS for authorised users. [VERIFIED-official] — [ecmwf-api-client README](https://github.com/ecmwf/ecmwf-api-client/blob/master/README.md)
- ECDS TIGGE dataset metadata [VERIFIED-official]:
  - Access: "Free access upon acceptance of applicable licences and terms of use".
  - Retrieve endpoint: `https://ecds.ecmwf.int/api/retrieve/v1/processes/tigge-forecasts`.
  - Temporal coverage 2006-10-01 to 2026-12-16 (two days before the date I checked).
  - Format GRIB2, 6-hourly, resolution "From 0.12° to 0.9375° depending on the centre".
  - Archiving continues in "another five-year phase (2024–2028)".
  - Discovery is also possible through the MARS TIGGE catalogue (https://apps.ecmwf.int/data-catalogues/tigge).
  - Source: [ECDS TIGGE overview](https://ecds.ecmwf.int/datasets/tigge-forecasts?tab=overview)
- The ECDS costing API returns a request "limit" of 1,000,000 (size units, roughly fields). A request for one month of NCMRWF (Jul 2024, 00+12 UTC, tp + mx2t6, perturbed, 40 steps, Maharashtra area) cost 64,480, well under the limit. The request keys the API accepted were: origin, year, month, day, time, level_type, variable, forecast_type, leadtime_hour, area [N, W, S, E], data_format. [VERIFIED-official] — [ECDS costing endpoint](https://ecds.ecmwf.int/api/retrieve/v1/processes/tigge-forecasts/costing)
- TIGGE licence (rev. 2) [VERIFIED-official]:
  - "Registration will provide you with access to the TIGGE data with a delay of **48 hours** after the initial time of the forecasts."
  - DWD, ECCC, ECMWF, KMA, NCEP and UKMO data are **CC BY 4.0**. ECMWF data are also under the ECMWF Terms of Use.
  - BoM, CMA, CPTEC, **IMD**, JMA, MF and **NCMRWF** data are **CC BY-NC 4.0**: "You may not use the material for commercial purposes".
  - Publications must acknowledge TIGGE.
  - Source: [TIGGE licence](https://cds.climate.copernicus.eu/licences/tigge-licence)
- A user forum thread shows TIGGE scripts generated on the ECDS form using `import cdsapi` with `dataset = "tigge-forecasts"`. [VERIFIED-3rd party, forum] — [ECMWF forum: HttpError 404 TIGGE via CDS API](https://forum.ecmwf.int/t/httperror-404-cannot-download-tigge-forecasts-via-cds-api/14899)
- The ECDS front page lists an announcement "S2S and TIGGE access method", published 2026-05-27. [VERIFIED-official, snippet only] — [ECDS home](https://ecds.ecmwf.int/); [forum announcement](https://forum.ecmwf.int/t/s2s-and-tigge-access-method/15020)

### Inferences
- [INFERRED] **Workflow:**
  1. Create an ECMWF/ECDS account.
  2. Accept the TIGGE licence on the dataset page.
  3. Put the ECDS API URL and key in `~/.cdsapirc` (a CSDN tutorial describes exactly this; not checked on an official page).
  4. Send one request per month per origin, using `area: [22.5, 72.5, 15.5, 81]`, the needed variables, and leadtime_hour 0-240.

  Because of server-side area extraction, only Maharashtra crops cross the network.
- [INFERRED] **Old dates sit on tape.** TIGGE data come from ECMWF's tape-backed MARS, so requests for old dates may queue. Batch by month and keep all steps, variables and members together in one request to reduce tape mounts. The dynamical.org README describes the same practice for MARS.
- [INFERRED] **Licence check for the hackathon:** CC BY-NC means a hackathon prototype (non-commercial demo) can use NCMRWF and IMD data with attribution. If the "Seva" prototype is later deployed commercially or sold, NCMRWF/IMD TIGGE data cannot be used, and the CC BY sources (ECMWF, NCEP) are the safer basis.

### Gaps
- I did not find official numbers for ECDS queue times, per-user concurrent request limits, or daily volume quotas. The migration user guide exists but I did not open it.
- The exact ECDS API URL for `.cdsapirc` was not confirmed from an official page.

---

## Q3. Alternatives if NCMRWF is missing or impractical (free sources, laptop crop, GB estimates)

### Takeaway
Ranked by fit for a laptop 2025 replay:
- **(a) TIGGE via ECDS from other centres.** ECMWF, NCEP, JMA, KMA and UKMO all have complete May-Oct 2025 coverage, including August, with the same parameters and server-side area cropping.
- **(b) dynamical.org cloud-optimised Zarr archives.** ECMWF IFS ENS (0.25°, 51 members, from 2020-10-15), AIFS ENS (from 2025-07-02) and GEFS (31 members, from 2020-10-01). All CC BY 4.0 and readable with xarray, so a Maharashtra slice is read without downloading global files.
- **(c) Raw GRIB on AWS** (ECMWF open data from Jan 2023; GEFS from 2017). Byte-range downloads via `.index`/`.idx` files work, but each message is a global field, so the volume is large.
- **IMD's own ensemble (IMD GEFS T1534) is also in TIGGE**, but it has the same 2025 gaps as NCMRWF (no August 2025).

### Cited Findings

**TIGGE other centres (ECDS)**
- Constraints day counts for total precipitation, perturbed, 00 UTC, 2025: ECMWF, NCEP, JMA, KMA, UKMO and ECCC have May-Oct complete (31/30/31/31/30/31). The same holds for mx2t6, and ECMWF/NCEP/JMA/KMA/UKMO are complete in every May-Oct from 2017/2018 to 2026. [VERIFIED-official] — [ECDS constraints JSON](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json)
- CMA total precipitation runs to 2024 but has **no 2025 data**, and CMA mx2t6 stops after May 2020. [VERIFIED-official] — same file
- Maximum lead time for total precipitation (2024): ECMWF 360 h, NCEP 384 h, CMA 360 h, KMA 288 h, JMA 264 h, NCMRWF and IMD 240 h, UKMO 174 h. [VERIFIED-official] — same file
- **IMD (`imd`, MARS `vabb`) in TIGGE** [VERIFIED-official]:
  - Configuration: T1534 L64 (~12 km), archived 0.12° x 0.12°, **20+1 members**, 0/12 UTC, d 0-10.
  - Data from **Jul 2020**, complete May-Oct for 2021-2024.
  - 2025 gaps: May 1-16 (+23-24); June 17-30 only; July 25 days; **August 0**; September 30; October 16 days.
  - Sources: [TIGGE Models](https://confluence.ecmwf.int/display/TIGGE/Models); constraints JSON
- TIGGE ensemble sizes and runs per the Models table: ECMWF 50+1 (0/12 UTC, d 0-15); NCEP 30+1 (0/6/12/18, d 0-16, archived 0.5°); JMA 50+1 (1.25° archived); KMA 25+1 (0.5°); UKMO 17+1. [VERIFIED-official] — [TIGGE Models](https://confluence.ecmwf.int/display/TIGGE/Models)

**ECMWF open data (real-time catalogue and cloud mirrors)**
- ECMWF's own open-data portal keeps only the most recent 12 forecast runs (about 2-3 days). [VERIFIED-official, snippet] — [ECMWF Open data](https://www.ecmwf.int/en/forecasts/datasets/open-data)
- AIFS deterministic and ensemble output are under CC BY 4.0 plus the ECMWF Terms of Use. [VERIFIED-official, snippet] — [AIFS Machine Learning data](https://www.ecmwf.int/en/forecasts/dataset/aifs-machine-learning-data)
- ECMWF finished moving its whole operational catalogue to CC BY 4.0 in October 2025. [VERIFIED-3rd party, arXiv] — [arXiv 2605.21673](https://arxiv.org/html/2605.21673v1)
- AWS bucket `s3://ecmwf-forecasts`, checked by public S3 listing [VERIFIED-official, bucket listing]:
  - Earliest date folder is **20230118**, with `0p4-beta/enfo` (ENS at 0.4°, about 2.6 GB per step file).
  - On 20250701, `ifs/0p25/enfo` files are about 6.1-6.3 GB per lead-time step, each with an `.index` file for byte ranges.
  - The 2025-07-01 ENS index lists 51 members (cf + 50 pf) and params including **tp, msl, 10u, 10v, 2t, mx2t3/mn2t3 (3-hourly max/min, not mx2t6)**, plus mucape, tcwv and pressure-level fields.
  - The `aifs-ens/0p25/enfo` folder is empty on 20250701, present on 20250715 and 20250801. The AIFS-ENS pf file at step 0 is about 4.0 GB.
  - Sources: [AWS registry ecmwf-forecasts](https://registry.opendata.aws/ecmwf-forecasts/); [bucket listing](https://ecmwf-forecasts.s3.amazonaws.com/?list-type=2&delimiter=/)
- Conflict: the dynamical.org README says the "public open data bucket (`ecmwf-forecasts`) only provides data from April 2024 onward". My listing shows folders from 2023-01-18 (0.4° beta). The difference is probably the 0.4° vs 0.25° product generation. [VERIFIED-3rd party] — [source.coop dynamical/ecmwf-ifs-grib](https://source.coop/dynamical/ecmwf-ifs-grib)

**dynamical.org (free cloud-optimised Icechunk Zarr; licence per STAC entry is CC-BY-4.0)**
- **ECMWF IFS ENS forecast, 15 day, 0.25°** [VERIFIED-3rd party]:
  - Init times 2020-10-15 to present, every 24 h, ensemble_member 0-50.
  - Steps 3 h (0-144 h) / 6 h (144-360 h).
  - 19 variables, including precipitation_surface, temperature_2m, pressure_reduced_to_mean_sea_level, wind_u/v_10m. **No max/min 2 m temperature in this store.**
  - A "virtual" 0.25° store from 2024-04-01 has 65 variables, including maximum_temperature_2m.
  - Sources: [dynamical IFS ENS](https://dynamical.org/catalog/models/ecmwf-ifs-ens/); [STAC](https://stac.dynamical.org/catalog.json)
- dynamical.org is backfilling raw ENS GRIB from MARS for **2016-03-08 to 2024-04-01** (0.25°, GRIB1). The archive is about 103 GB per date globally and still "being backfilled". [VERIFIED-3rd party] — [source.coop dynamical/ecmwf-ifs-grib](https://source.coop/dynamical/ecmwf-ifs-grib)
- **ECMWF AIFS ENS forecast:** init times from 2025-07-02, members 0-50, 0.25°, 15 days. Includes precipitation_surface, temperature_2m, MSLP and 10 m wind, but no Tmax. [VERIFIED-3rd party] — [STAC](https://stac.dynamical.org/catalog.json)
- **NOAA GEFS forecast, 35 day:** init times from 2020-10-01, members 0-30. 0.25° to 240 h, then 0.5°. Includes precipitation_surface, **maximum_temperature_2m**, minimum_temperature_2m, MSLP and 10 m wind. Licence CC-BY-4.0. A "GEFS analysis" store covers 2000-01-01 to present. [VERIFIED-3rd party] — [dynamical GEFS](https://dynamical.org/catalog/models/noaa-gefs/); [STAC](https://stac.dynamical.org/catalog.json)

**NOAA GEFS on AWS (raw GRIB2)**
- `s3://noaa-gefs-pds` [VERIFIED-official, bucket listing]:
  - Starts at gefs.20170101.
  - 2025 layout is `atmos/pgrb2sp25` (0.25°), `pgrb2ap5` and `pgrb2bp5` (0.5°), each file with an `.idx` for byte ranges. For example, the 0.25° ensemble-mean file at f003 is about 17.9 MB.
  - 2019 layout uses the older `pgrb2a/pgrb2b` (GEFS v11).
  - Source: [noaa-gefs-pds listing](https://noaa-gefs-pds.s3.amazonaws.com/?list-type=2&delimiter=/)
- The NCEP TIGGE metadata "Latest" date is 2020-09-23 (C384 L64, 30+1). This matches the GEFSv12 implementation. [VERIFIED-official] — [TIGGE Models](https://confluence.ecmwf.int/display/TIGGE/Models)
- Herbie's GEFS template covers "GEFS (2017-Present) and GEFS Re-forecast (2000-2019)". Archives: aws begins 2017-01-01, google 2021-01-01. Herbie's ECMWF template reads IFS/AIFS open data from aws/google/azure, including `aifs-ens/0p25/enfo`. [VERIFIED-3rd party, source code] — [Herbie gefs.py](https://github.com/blaylockbk/Herbie/blob/main/src/herbie/models/gefs.py); [Herbie ecmwf.py](https://github.com/blaylockbk/Herbie/blob/main/src/herbie/models/ecmwf.py)

**Indian public ensemble products**
- The NCMRWF "Weather Products" dashboard offers ensemble EPSgrams and similar products as web graphics. I found no public gridded NEPS-G download there. [VERIFIED-official, snippet] — [NCMRWF forecast dashboard](https://nwp.ncmrwf.gov.in/forecast-dashboard)
- A research report states that NEPS-G provides 23-member 3-hourly accumulated precipitation forecasts to 10 days. [VERIFIED-official] — [NCMRWF BCWC report](https://nwp.ncmrwf.gov.in/publication/BCWC_Report_Bhutan_Final.pdf)

### Inferences
- [INFERRED] **Volume, NCMRWF via ECDS with area crop:**
  - About 2,800 points per field x roughly 2 bytes, plus GRIB overhead, gives about 5-8 KB per field.
  - One JJAS season, 00+12 UTC, 12 members, 40 steps, tp + mx2t6 is about 234k fields, so **about 1.5-2 GB**. Adding msl, 10u and 10v brings it to about 4-5 GB.
  - 2018-2025 for tp + mx2t6 comes to **about 10-15 GB** (about half that with 00 UTC only).
- [INFERRED] **Volume, ECMWF ENS via ECDS** (51 members, 0.25° after Oct 2026, likely 0.5° or similar before): the Maharashtra crop is about 30 x 35 points. One JJAS season, 00 UTC, steps to 240 h (41 steps), tp + mx2t6 is about 0.5M fields, roughly 2-4 GB per season, so **about 15-30 GB** for 2018-2025. Cut this by keeping only days 1-5 or only 24 h steps for tp. mx2t6 needs all 6-hourly steps to build daily maxima.
- [INFERRED] **Volume, raw AWS GRIB:** each message is a global field, so byte ranges save little. The ECMWF ENS 0.25° tp field for one member and step is on the order of 1 MB. 51 members x 41 steps x 2 vars x 122 days is about **5 TB per season** before cropping. Not laptop-feasible. Use dynamical.org Zarr (lazy xarray slicing) or ECDS instead.
- [INFERRED] **Volume, dynamical.org Zarr:** about 30 x 35 points x 51 members x 85 steps x 4 bytes is about 18 MB per variable per init, uncompressed. JJAS is about 2-4 GB per variable per season, plus chunk over-read. This is fine on a laptop if run variable by variable.
- [INFERRED] **Best substitute for August 2025 and the early-June gap:** ECMWF ENS (from TIGGE or dynamical.org) or NCEP GEFS. With a mixed-source replay, the EFI must use each source's own model climate. Do not mix an NCMRWF forecast with an ECMWF model climate.

### Gaps
- I did not confirm the exact archived grid of ECMWF ENS fields in TIGGE before Oct 2026. It is needed for precise GB estimates.
- I did not research IMD Extended Range Forecast (ERF) or IITM GEFS public gridded downloads in depth. I found no evidence that they are publicly downloadable as gridded ensemble data. IMD's GEFS is in TIGGE (CC BY-NC).
- I did not check NOMADS retention or Google Cloud / Azure GEFS mirrors beyond Herbie's notes.
- I did not verify whether the AWS ECMWF bucket has any 2025 gaps. I spot-checked 2025-07-01, 07-15, 07-25, 08-01 and 10-01 only.

---

## Q4. Which option gives a credible "model climate" (reforecasts or long operational archive) for EFI?

### Takeaway
There are three credible paths:
- **(1) NCMRWF NEPS-G v3 operational archive in TIGGE, 2020-2024.** Same model version as the 2025 forecasts, 12 members x 2 runs/day, 5 complete seasons. Good for the parts of 2025 that exist, but August 2025 is missing.
- **(2) NOAA GEFSv12 reforecast, 2000-2019.** Same model as operational GEFS from Sep 2020. 5 members daily (11 weekly), free on AWS, no login. This is the most "textbook" reforecast-based M-climate, and 2025 GEFS forecasts are complete.
- **(3) ECMWF reforecasts in the S2S reforecasts dataset on ECDS.** Hindcast years 1995-2026 exist, with tp and mx2t6, but at S2S (coarse) resolution, and the CC BY rules still apply. ECMWF ENS changes cycle almost every year, so using 2018-2024 operational ENS from TIGGE as an M-climate mixes model versions.

### Cited Findings
- GEFSv12 reforecasts span 2000-2019, "generated only once per day, from 00 UTC initial conditions, and only 5 members… Once weekly, an 11-member reforecast was generated… to +35 days". Licence: NOAA open data, attribution requested. [VERIFIED-official] — [AWS registry: NOAA GEFS Re-forecast](https://registry.opendata.aws/noaa-gefs-reforecast/)
- Bucket check `s3://noaa-gefs-retrospective/GEFSv12/reforecast/` [VERIFIED-official, bucket listing]:
  - Year folders run 2000-2019. The 2020 folder holds a single stray 2010070100 entry.
  - 2019-07-01 and 07-02 have members c00 + p01-p04. 2019-07-03 (a Wednesday) has c00 + p01-p10.
  - Each member has `Days:1-10` and `Days:10-16` folders, with one GRIB2 per variable for the whole 10 days, plus `.idx`. Examples: `apcp_sfc` (about 26.7 MB per member-date, global 0.25°), `tmax_2m`, `tmin_2m`, `tmp_2m`, `pres_msl`, `ugrd_hgt`/`vgrd_hgt` (10 m), `cape_sfc`, `pwat_eatm`, `soilw_bgrnd`.
  - Source: [noaa-gefs-retrospective bucket](https://noaa-gefs-retrospective.s3.amazonaws.com/index.html)
- The ECDS S2S reforecasts collection ("since 2015", temporal extent 2011-03-01 to 2027-02-09) has origins kma, hmcr, ukmo, **ecmwf**, eccc, cma, iap_cas, ncep, bom, cnrm, cptec, jma and cnr_isac. **There is no NCMRWF or IMD.** All include total precipitation and maximum_2_m_temperature_in_the_last_6_hours. ECMWF hindcast years run 1995-2026 (lead up to 1104 h). [VERIFIED-official] — [ECDS S2S reforecasts catalogue](https://ecds.ecmwf.int/api/catalogue/v1/collections/s2s-reforecasts) and its constraints file
- NEPS v3 is the same model version from 2020-06-11 to 2025-10-23 in TIGGE. [VERIFIED-official] — [NCMRWF TIGGE metadata xlsx](https://confluence.ecmwf.int/download/attachments/40109876/TIGGE_metadata_DEMS.20261001.xlsx?version=1&modificationDate=1792150409232&api=v2)
- NCMRWF TIGGE May-Oct coverage is complete for 2018-2024 at both 00 and 12 UTC. [VERIFIED-official] — [ECDS constraints JSON](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json)

### Inferences
- [INFERRED] **Option A, "NCMRWF-native" (best story for an India/Maharashtra hackathon):**
  - Forecasts: NEPS v3 2025 (Jun 19-30, Jul, Sep).
  - M-climate: NEPS v3 2020 (Jun 11 onward) to 2024. Use a ±15-day window around each date, both runs, and 12 members, which gives about 5 years x 31 days x 2 runs x 12 members = about 3,700 values per lead time and grid point. That is enough for EFI-style CDF comparison.
  - Weaknesses: August 2025 and the onset period cannot be replayed, and the data are CC BY-NC.
- [INFERRED] **Option B, "GEFS-native" (most robust):**
  - M-climate: GEFSv12 reforecast 2000-2019 for May-Oct. Use a ±15-day window, 5 members daily, about 20 x 31 x 5 = about 3,100 values per lead time and point.
  - Forecasts: GEFS operational 2025 (31 members, complete season), via dynamical.org Zarr (no raw GRIB needed) or noaa-gefs-pds.
  - Volume: the reforecast is global per message, so for laptop scale download only apcp_sfc and tmax_2m, Days:1-10, the 5 members, and JJAS ±15 days. That is about 20 yrs x 150 days x 5 members x (26.7 + about 30) MB, which is **about 0.8-0.9 TB streamed**. Crop to Maharashtra and discard as you go, leaving about 1-2 GB on disk. To cut transfer, use only 2010-2019 (about 0.4 TB) or only weekly 11-member dates (about 20 x 22 x 11 x 57 MB = about 0.28 TB).
  - CC BY / NOAA open licence, so no non-commercial restriction.
- [INFERRED] **Option C, ECMWF:** ECMWF's own EFI uses its reforecasts. The S2S reforecast copy on ECDS is free but coarse and twice-weekly, which makes it adequate for a demo. Building an M-climate from 2018-2024 operational ENS in TIGGE (about 15-30 GB for the crop) is simpler but mixes 6+ IFS cycles.
- [INFERRED] **Hybrid for a complete 2025 season:** use NCMRWF where available (with the NCMRWF 2020-24 M-climate). For August 2025 and the onset period, use GEFS (with the GEFS reforecast M-climate) or ECMWF. Label each panel with its source.

### Gaps
- I did not verify S2S reforecast grid resolution, member count or start-date frequency for ECMWF on ECDS. From memory it is 11 members, twice weekly, 1.5° grid. This must be checked.
- I did not verify that GEFSv12 is still the operational version throughout 2025, though nothing found suggests a change. The TIGGE NCEP metadata "Latest" remains 2020-09-23.
- The per-file sizes of GEFS reforecast `tmax_2m` and of the Days:10-16 files were not measured; I extrapolated from `apcp_sfc` at 26.7 MB.
