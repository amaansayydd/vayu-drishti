# Bridge NCMRWF's August gap to replay 2025

Everything VAYU-DRISHTI needs can be built at zero cost on laptops plus free Kaggle and Streamlit Community Cloud accounts. But two of the repo's base assumptions are now wrong. First, **the `ecmwf-api-client` route to TIGGE closed on 27 May 2026**. TIGGE is now served through the ECMWF Data Store (ECDS) with a `cdsapi`-style client ([ECMWF decommissioning notice](https://confluence.ecmwf.int/display/DAC/Decommissioning+of+ECMWF+Public+Datasets+Service)). Second, **TIGGE has no NCMRWF NEPS-G data for any day of August 2025, and none for roughly 17 May to 16 June 2025** ([ECDS constraints file](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json)). The 16–18 August Mukhed cloudburst, the repo's headline event, falls inside that gap. The workable plan is a **hybrid replay**:

- **September 2025** (the 19–22 September Marathwada deluge, which NCMRWF covers completely) as the NCMRWF-native flagship, scored against a NEPS-G v3 model climate built from 2020–2024.
- **August 2025** from NOAA GEFS or ECMWF ENS, each scored against its own model climate.
- **Verification** against IMD's provisional real-time 0.25° grids and IMERG Final, because IMD's final 2025 gridded year is not yet published.
- **Taluka polygons** from OpenStreetMap, which has all 16 Nanded talukas with Marathi names, instead of Census/DataMeet layers.

On the competition side, the Maharashtra Zone closed submissions on 30 November 2026. The announced 7 December Nagpur finale has no published results. The judges score "technology maturity" and "likelihood of actual use", and the finale includes a live demonstration ([official portal](https://sevainnovationchallenge.in/); [DGIPR release](https://mahasamvad.in/216602/)). So the most valuable thing the team can do now is make the September replay run end to end, then confirm its status with the organisers.

## The repo's TIGGE route is closed, and NCMRWF skips August 2025

### What changed in TIGGE access

The ECMWF Web API stopped serving TIGGE in May 2026. The `ecmwf-api-client` README now says the Public Datasets Service has been decommissioned and that TIGGE has moved to ECDS ([ecmwf-api-client README](https://github.com/ecmwf/ecmwf-api-client/blob/master/README.md)). This affects `vayu/ingest/tigge.py`, `pyproject.toml`, `environment.yml` and the README's `~/.ecmwfapirc` instructions.

How ECDS works:

- **Access and terms.** Access is free once you accept the TIGGE licence. Data comes as GRIB2 with a **48-hour delay** ([ECDS TIGGE overview](https://ecds.ecmwf.int/datasets/tigge-forecasts?tab=overview); [TIGGE licence](https://cds.climate.copernicus.eu/licences/tigge-licence)).
- **Request format.** The ECDS costing endpoint accepts these keys: `origin`, `year`, `month`, `day`, `time`, `level_type`, `variable`, `forecast_type`, `leadtime_hour`, `area` and `data_format`. The origin name is `ncmrwf`, not the MARS code `dems`. Variable names are words such as `total_precipitation` and `maximum_2_m_temperature_in_the_last_6_hours` ([ECDS costing endpoint](https://ecds.ecmwf.int/api/retrieve/v1/processes/tigge-forecasts/costing)).
- **Size.** One month of Maharashtra-cropped NCMRWF data (both runs, rain plus Tmax, all perturbed members) cost 64,480 units against a per-request limit of 1,000,000. Monthly requests fit comfortably.
- **No regridding or member selection.** The accepted keys include no `grid` and no `number`. The request has to drop the config's `grid: 0.125/0.125` and `perturbed_numbers: 1/to/11`, take the native grid, and take "all members". The native grid is **0.18° longitude × 0.12° latitude** ([NCMRWF TIGGE metadata](https://confluence.ecmwf.int/download/attachments/40109876/TIGGE_metadata_DEMS.20261001.xlsx?version=1&modificationDate=1792150409232&api=v2)).

### What NCMRWF data exists

The archive itself is in good shape for the model climate. NEPS-G v3 (UM11.2, GA7.2 physics) ran unchanged from **11 June 2020 to 23 October 2025**, with **11 perturbed members plus a control** at both 00 and 12 UTC, out to 240 hours ([TIGGE model upgrades](https://confluence.ecmwf.int/spaces/TIGGE/pages/53523308/Model+upgrades); [NCMRWF metadata](https://confluence.ecmwf.int/download/attachments/40109876/TIGGE_metadata_DEMS.20261001.xlsx?version=1&modificationDate=1792150409232&api=v2)). This confirms the repo's previously unverified 2020 upgrade split.

May–October is complete for every year 2018–2024. Rain, max 2 m temperature, MSLP and 10 m winds are archived in every year ([constraints file](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json)). That closes the KICKOFF's open risk about missing fields.

2025 is the problem:

| 2025 period | NCMRWF 00 UTC coverage |
|---|---|
| May | 1–16 only |
| June | 19–30 only (28th missing) |
| July | Complete |
| August | Nothing |
| September | Complete |
| October | Partial (24 days within 1–27) |

([same constraints file](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json))

IMD's own T1534 ensemble, also in TIGGE, has the same empty August. It is no substitute.

### Two smaller checks for the ingest code

**Member count.** The costing API counts 13 fields per perturbed request for NCMRWF, while the metadata says 11 perturbed plus a control. Count the `number` keys in the first real GRIB before trusting the 23-member layout in `vayu/ingest/grib.py`.

**Lagged members on day 10.** `shift_steps` turns `0/to/240` into `12/to/252`, but NCMRWF stops at 240 hours ([constraints file](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json)). The lagged request will fail or come back short. Lead day 10 will have only 12 members.

### Other free sources that cover August 2025

| Source | 2025 coverage | Members / grid | Model climate path | Licence | Laptop fit |
|---|---|---|---|---|---|
| NCMRWF NEPS-G v3 via ECDS | Jul, Sep full; Aug none; most of 17 May–18 Jun missing | 11+1 per run, 0.18°×0.12° | Operational archive Jun 2020–2024, same model version | CC BY-NC | Excellent (server-side crop) |
| NOAA GEFS via dynamical.org Zarr | Full season | 31 members, 0.25° to 240 h, has Tmax | GEFSv12 reforecast 2000–2019 or operational archive since Oct 2020 | CC BY 4.0 | Very good (lazy slicing) |
| ECMWF IFS ENS via ECDS or dynamical.org | Full season | 51 members, 0.25°; main Zarr lacks Tmax | Operational archive mixes 6+ IFS cycles; S2S reforecasts coarse | CC BY 4.0 | Good |
| ECMWF AIFS ENS (dynamical.org) | From 2 Jul 2025 | 51 members, 0.25° | None (archive too short) | CC BY 4.0 | Good, but no EFI basis |
| Raw GRIB on AWS (ECMWF, GEFS) | Full | Global files only | Same as above | CC BY | Poor: ~5 TB/season before cropping (our estimate) |

Sources: [ECDS constraints](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json), [dynamical GEFS](https://dynamical.org/catalog/models/noaa-gefs/), [dynamical IFS ENS](https://dynamical.org/catalog/models/ecmwf-ifs-ens/), [dynamical STAC](https://stac.dynamical.org/catalog.json), [GEFS reforecast registry](https://registry.opendata.aws/noaa-gefs-reforecast/), [ECMWF AWS bucket](https://registry.opendata.aws/ecmwf-forecasts/).

Through ECDS, the other TIGGE centres (ECMWF, NCEP, JMA, KMA, UKMO) have complete May–October 2025 coverage, including August, for both rain and 6-hourly Tmax.

dynamical.org offers ECMWF IFS ENS from October 2020 and GEFS from October 2020 as cloud-optimised Zarr. xarray can read just a Maharashtra slice without downloading global files ([dynamical IFS ENS](https://dynamical.org/catalog/models/ecmwf-ifs-ens/); [dynamical GEFS](https://dynamical.org/catalog/models/noaa-gefs/)). One extra benefit, which is our inference: both stores have **3-hourly steps out to 144 hours**. That lets the team build rain days ending at 03 UTC, matching IMD's 08:30 IST rainfall day. NCMRWF's 6-hourly steps cannot do this, so the config approximates the IMD day with 00–00 UTC days.

## Score each model against its own climate

The repo's rule is to score NEPS-G only against NEPS-G's own past forecasts. The research supports it, and the same rule has to be applied separately to each source in the hybrid.

**For NCMRWF.** Pool NEPS-G v3 runs from 2020–2024 within ±15 days of each date, using both daily runs and all 12 members. By our arithmetic that gives about **3,700 values per grid point and lead time**, enough for a stable EFI comparison. `vayu/climate/model_climate.py` already drops runs from before the 11 June 2020 split for 2025 targets, so the configured 2018 and 2019 years add download cost but no samples.

**For GEFS (August).** There are two consistent options:

- **Reforecast.** The GEFSv12 reforecast runs from 2000 to 2019, with 5 members daily and 11 weekly. It is free on AWS without a login ([AWS registry](https://registry.opendata.aws/noaa-gefs-reforecast/)). Its files are global, about 27 MB per member, date and variable ([bucket listing](https://noaa-gefs-retrospective.s3.amazonaws.com/index.html)). Building a Maharashtra climate would stream roughly 0.3–0.9 TB (our estimate). That is a Kaggle job, not a home-broadband job.
- **Operational archive (lighter).** Use GEFS operational forecasts since October 2020 from dynamical.org. TIGGE's NCEP metadata dates the current 30+1-member configuration to September 2020 ([TIGGE Models](https://confluence.ecmwf.int/display/TIGGE/Models)), so this is the same model version, much like the NCMRWF approach. We found no source confirming that GEFS was unchanged through 2025, so check before relying on it.

**For ECMWF.** Using ECMWF's operational archive as a model climate mixes several IFS cycles. The free S2S reforecasts on ECDS cover 1995–2026 hindcasts but at coarse resolution ([ECDS S2S reforecasts](https://ecds.ecmwf.int/api/catalogue/v1/collections/s2s-reforecasts)). GEFS is the cleaner choice for August.

**Never mix sources.** Do not score an NCMRWF forecast against a GEFS or ECMWF climate. Label every dashboard panel with the model that produced it.

### Data volumes and licences

The downloads are small. NCMRWF over a Maharashtra box is about 2,800 grid points per field. One June–September season of rain plus Tmax, both runs, all lead times, comes to roughly **1.5–2 GB**. 2018–2025 would be about 10–15 GB. These are the research team's estimates from the native grid and the costing API, not measured downloads ([costing endpoint](https://ecds.ecmwf.int/api/retrieve/v1/processes/tigge-forecasts/costing)).

Licences differ by source. **NCMRWF and IMD data in TIGGE are CC BY-NC 4.0**, while ECMWF and NCEP are CC BY 4.0 ([TIGGE licence](https://cds.climate.copernicus.eu/licences/tigge-licence)). That is fine for a hackathon demo. But a ₹10 lakh government work order is a paid service contract, and running it on NCMRWF TIGGE data could count as commercial use. That is our reading, not a legal opinion. A funded pilot should run on CC BY sources or under a direct agreement with NCMRWF.

### Why TIGGE cannot run a live 2027 pilot

TIGGE's 48-hour delay rules out real-time warnings. NCMRWF also changed models. Since 1 October 2026 TIGGE carries **MFS-ENS v4 ("Mithuna")** instead of NEPS-G: 22 perturbed members plus a control, about 20 km, output at 0.25° ([NCMRWF metadata](https://confluence.ecmwf.int/download/attachments/40109876/TIGGE_metadata_DEMS.20261001.xlsx?version=1&modificationDate=1792150409232&api=v2)). The KICKOFF expects 44 members, which is wrong. A 2027 NCMRWF-based pilot would have less than a year of Mithuna archive for its model climate. The 2027 pilot plan needs either a direct real-time NCMRWF feed or ECMWF open data. ECMWF open data is real-time and CC BY but keeps only the latest 12 runs ([ECMWF open data](https://www.ecmwf.int/en/forecasts/datasets/open-data)).

## Laptops plus Kaggle cover every compute step

No step needs paid GPUs or government compute.

**Kaggle for the heavy one-off jobs.** CPU sessions give 4 cores and **30 GB RAM** for up to 12 hours, 20 GB of saved output, internet access by default, and a weekly GPU quota of about **30 hours** ([Kaggle notebooks docs](https://www.kaggle.com/docs/notebooks); [Kaggle GPU docs](https://www.kaggle.com/docs/efficient-gpu-usage)). Use it to:

- build the model-climate quantiles once (for example 100 percentiles per point, lead time and season), so each forecast's EFI then runs in seconds on any laptop;
- stream the GEFS reforecast if that route is chosen;
- train the optional U-Net.

**Backups.** SageMaker Studio Lab gives 16 GB RAM, 15 GB of persistent storage and 4 GPU-hours a day, after a 1–5 day waitlist ([Studio Lab FAQ](https://studiolab.sagemaker.aws/faq)). Colab's free tier does not publish its limits, so do not plan around it ([Colab FAQ](https://research.google.com/colaboratory/faq.html)).

**Tracking.** TempestExtremes installs from conda-forge and officially supports macOS and Linux. Native Windows support is experimental, so Windows teammates should use WSL2 ([TempestExtremes README](https://github.com/ClimateGlobalChange/tempestextremes)).

**Downscaling.** The baselines come before any network. `ibicus` (in the ecmwf-projects GitHub organisation) provides quantile mapping and quantile delta mapping with precipitation presets and metrics such as wet-day counts ([ibicus docs](https://ibicus.readthedocs.io/en/latest/getting_started/overview.html)). Random-forest downscaling is another proven baseline that runs on a CPU ([Prec-DWARF, WRR 2016](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1002/2016WR019034)). By our arithmetic, a small U-Net on the Maharashtra crop should train on a laptop CPU in hours, not days. No published benchmark backs this, so run a one-epoch timing test before committing. A related point for the pitch: an IITM-led comparison found that an SR-GAN, not a U-Net, performed best for downscaling IMD rainfall ([Kumar et al., arXiv:2207.00808](https://arxiv.org/abs/2207.00808)). So "our U-Net beats quantile mapping" is a modest claim and should be presented as one.

**Hosting.** Streamlit Community Cloud is free but capped at **2.7 GB RAM and 2 CPU cores**, and apps sleep after 12 hours without traffic ([Streamlit docs](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app)). The app should only read small precomputed outputs: per-run EFI crops, taluka colours and CAP files. Open it shortly before any judging session so it is awake. Hugging Face Spaces is no longer a free fallback for Streamlit, because Docker and Gradio Spaces now require a paid plan ([HF Spaces docs](https://huggingface.co/docs/hub/spaces-overview)). If the team wants an always-on VM, Azure for Students gives USD 100 of credit for 12 months with a college email ([Microsoft Learn](https://learn.microsoft.com/en-us/azure/education-hub/azure-dev-tools-teaching/program-faq)).

**Government compute is a pitch line, not a plan.** IndiaAI compute is subsidised rather than free. Requests are accepted between the 1st and 25th of the month, and approvals are published on the 10th of the next month ([IndiaAI Compute Portal](https://compute.indiaai.gov.in/)). NSM/PARAM's free Rs 1 lakh credit needs a faculty PI and a proposal ([NSM SoP](https://nsmindia.in/wp-content/uploads/2025/07/NSM-SoP-AllocationAndAccount_latest.pdf)). Both are worth naming as the route to statewide scale, but neither suits a prototype.

## Verification uses provisional IMD grids and reconstructed warnings

### Ground-truth data

**IMD's final 2025 gridded data is not out.** On 18 December 2026, IMD Pune's archive pages still listed 0.25° rainfall for 1901–2024 and 1° temperature for 1951–2024 ([IMD rainfall page](https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html); [IMD Tmax page](https://www.imdpune.gov.in/cmpg/Griddata/Max_1_Bin.html)). The usable source is IMD's **provisional real-time product**: 0.25° rainfall and 0.5° Tmax/Tmin, loaded with `imdlib` using `source='realtime'`, no login required ([imdlib docs](https://imdlib.readthedocs.io/en/latest/Usage.html)). `imdlib` can also clip to `district='Nanded'` or the Godavari basin. Every result should carry the label "verified against provisional IMD real-time analysis", and scores should be recomputed when the final year appears.

**IMERG V07 Final is the second truth source.** It is 0.1° and has been available since early 2026, given its roughly 3.5-month latency ([NASA GPM](https://gpm.nasa.gov/taxonomy/term/1417)). At 0.1° it resolves Nanded about six times more finely than IMD's grid. It needs a free Earthdata login, or it can be used in Google Earth Engine ([GPM_3IMERGDF](https://www.earthdata.nasa.gov/data/catalog/ges-disc-gpm-3imergdf-07)). Use Final, not the Early or Late runs, for scoring.

**ERA5 is a fallback for temperature only.** It is final for June–September 2025 ([ERA5 documentation](https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation)). Its rainfall is a model field, not an observation.

**IMDAA's 2025 status is unknown.** Do not plan on it.

### The event list

The documented Nanded events give the replay its test cases:

- **E1, 16–18 August 2025.** Mukhed–Mukramabad cloudburst. The Chief Minister cited **206 mm** ([NDTV Marathi](https://marathi.ndtv.com/maharashtra/rain-big-news-mukhed-cloudburst-nanded-rain-news-calling-out-the-army-maharashtra-rain-alert-9107388)). Revenue authorities counted seven of Marathwada's 11 rain deaths in Nanded ([Times of India](https://timesofindia.indiatimes.com/city/aurangabad/marathwada-rain-toll-rises-to-11-extensive-kharif-crop-loss-across-state/articleshow/123395162.cms)).
- **E2, about 19–22 September 2025.** Marathwada deluge. Over 1.8 million acres of crops were reported damaged in Nanded alone ([Down To Earth](https://www.downtoearth.org.in/climate-change/maharashtras-drought-prone-regions-experience-deluge-as-extreme-rainfall-washes-7-million-acres-of-agricultural-land)).

Spatial scale matters here. The 206 mm figure is a point or circle value, while one report gave **68 mm at Nanded** for the same 24 hours ([iGrain](https://www.igrain.in/posts/heavy-rains-cause-damage-to-kharif-crops-in)). A 0.25° cell average will sit far below the point value. Score at taluka or cell scale, and never compare a grid forecast with a gauge peak.

### Rain thresholds and heatwave cases

The research did not verify the config's IMD rain thresholds (64.5, 115.6 and 204.5 mm/day). Nothing contradicts them, but confirm them against IMD's terminology document. Remember that they are station thresholds being applied to grid-cell values.

Heatwaves mostly fall outside June–September. A heatwave demo would need an April–May 2025 case. NCMRWF covers 1–16 May 2025, and its April 2025 day counts were not checked.

### The official-warning baseline must be rebuilt by hand

**No public archive of IMD's daily district colour warnings for 2025 was found.** The district warnings page is a live GIS map ([IMD district warnings](https://mausam.imd.gov.in/responsive/districtWiseWarningGIS.php)), and SACHET exposes only a live CAP feed ([SACHET](https://sachet.ndma.gov.in/)). IMD's national press releases are archived as PDFs at date-patterned URLs, such as the 31 August 2025 release ([IMD press release](https://internal.imd.gov.in/press_release/20250831_pr_4262.pdf)). They give subdivision-level warnings for Marathwada.

The feasible baseline is:

1. Parse June–September 2025 press releases for Marathwada.
2. Add colour alerts reported in the news.
3. Write to IMD Mumbai or Pune asking for Nanded's district warning archive.

Comparisons will be at subdivision scale unless IMD replies.

**Local station data.** Maharain shows that Mahavedh now runs **2,335 circle-level automatic weather stations**, not the ~2,065 in the KICKOFF. Its daily rainfall runs 08:30 to 08:30 IST, and values may be corrected for up to three days ([Maharain](https://maharain.maharashtra.gov.in/)). We confirmed no bulk download. Circle values for Nanded event days appear in the press ([Agrowon](https://agrowon.esakal.com/agro-special/nanded-flood-alert-24-circles-record-excess-rainfall-over-50000-hectares-crops-damaged-mj18)). Hand-collecting values for three to five key days is enough for event-based checks. A formal data request through the district disaster management office can run in parallel.

## OpenStreetMap supplies all 16 talukas, with Marathi names

The KICKOFF's plan to use "Census 2011 sub-district shapefiles from DataMeet" does not work. **DataMeet's `maps` repository has no taluka layer**, only states, districts and constituencies ([datameet/maps](https://github.com/datameet/maps)).

**GADM 4.1 is unusable for Nanded.** It has only 8 of 16 talukas, misspells names such as "Mukher" and "Kandahar", has no Marathi names, and its licence forbids redistribution ([GADM licence](https://gadm.org/license.html)).

**Use OpenStreetMap for Nanded.** Nanded district (relation 1991143) contains exactly 16 `admin_level=6` taluka relations. Each has a `name:mr` tag and a Wikidata ID, under ODbL ([OSM relation](https://www.openstreetmap.org/relation/1991143); [Overpass](https://overpass-api.de/api/interpreter)). This matches the Collectorate's official list of 16 talukas ([Nanded Collectorate](https://nanded.gov.in/en/tehsil/)).

**Cross-checks and codes:**

- **geoBoundaries IND ADM3** (LGD-based, about 2018 vintage, ODbL) also has all 16. It carries no district field, so it needs a spatial join to ADM2, which also makes it the best Maharashtra-wide taluka layer ([geoBoundaries ADM3](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM3/)).
- **LGD codes** can be matched by name from the ramSeraph daily mirror ([ramSeraph LGD](https://ramseraph.github.io/opendata/lgd/)). Watch for spelling variants: Mahur/Mahoor, Umri/Umari and Deglur/Degloor.

**Revenue circles.** No free revenue-circle polygons exist publicly. MRSAC's admin layers need a token ([MRSAC server](https://gsc.mrsac.org.in/server/rest/services?f=json)). Any circle view must be approximate: either DataMeet village polygons (ODbL, Census 2001 codes) merged into circles ([DataMeet villages](https://projects.datameet.org/indian_village_boundaries/mh/)), or Thiessen polygons around Mahavedh stations.

**Licences and map display:**

- Show an attribution line for OSM and geoBoundaries.
- A published cleaned GeoJSON must stay under ODbL.
- Keep the map zoomed to Maharashtra. India's 2021 geospatial guidelines make Survey of India boundary data the standard for any India-wide political map ([SoI guidelines](https://onlinemaps.surveyofindia.gov.in/GeospatialGuidelines.aspx)).

## Maharashtra Zone judging rewards a working, adoptable demo

### Which competition this is

The Maharashtra Zone Seva First challenge is run by the state's Department of Skills, Employment, Entrepreneurship and Innovation with MSInS. It uses **10 sectors with 50 sub-sectors**, not the national MIC edition's "Samriddh Annadata" themes that appear in the team's earlier material ([official portal](https://sevainnovationchallenge.in/); [MIC edition](https://sevafirst.mic.gov.in/)). Sub-themes the government has named include **climate-resilient agriculture**, **urban flood management** and **Marathi-first AI** ([DGIPR](https://mahasamvad.in/216602/)). VAYU-DRISHTI fits these directly. An entry can be filed under only one primary sector ([guidelines](https://sevainnovationchallenge.in/guidelines.html)), so the team should confirm which one it chose.

### Timeline and current stage

- **Deadline extensions.** The deadline moved from 17 October to 30 October, and registered applicants could finish submissions until 30 November 2026 ([official portal](https://sevainnovationchallenge.in/); [DGIPR, 19 Oct](https://mahasamvad.in/219179/)).
- **Scale.** About **16,057 ideas** were submitted ([Naya Maharashtra](https://nayamaharashtra.com/general/maharashtra-seva-first-challenge-gets-more-than-1-lakh-registrations)).
- **Selection stages.** Administrative scrutiny, two independent online evaluations, a technical and impact assessment, finalist validation, then a Grand Jury. About 200 finalists, roughly 20 per sector, go to an exhibition with a **live demonstration** ([official FAQ](https://sevainnovationchallenge.in/); [DGIPR](https://mahasamvad.in/216602/)).
- **Finale status unknown.** We found no evidence that the 7 December Nagpur finale took place. The brief's dates for assessment (18–29 October) and online presentations (16–25 November) are pre-extension and probably stale.

### Prizes and what judges check

The prize is a **work order of up to ₹10 lakh** per winner, subject to due diligence, not cash ([official portal](https://sevainnovationchallenge.in/)). Judges score problem relevance, novelty, **technology maturity**, impact, scalability, **implementation capacity** and **likelihood of real use** ([DGIPR](https://mahasamvad.in/216602/)).

That combination favours three things:

- **A reproducible replay.** The September event works end to end on the NCMRWF data that actually exists.
- **A named buyer.** For example the Agriculture Department, Relief & Rehabilitation, or the Nanded district disaster office, with a per-district cost.
- **Honest stage claims.** Finalist validation checks what the application says about prototype status ([guidelines](https://sevainnovationchallenge.in/guidelines.html)).

### Fallback routes

If the team is not shortlisted, the same demo can go to Smart India Hackathon's next cycle. SIH 2026 nominations closed on 9 October 2026 ([SIH](https://www.sih.gov.in/)). It can also go to the proposed CM MahaFund loans for young innovators ([Naya Maharashtra](https://nayamaharashtra.com/general/maharashtra-seva-first-challenge-gets-more-than-1-lakh-registrations)).

## Repo assumptions the research overturns

| Assumption (where) | What the research shows | Change |
|---|---|---|
| TIGGE via `ecmwf-api-client`, `~/.ecmwfapirc` (`vayu/ingest/tigge.py`, `pyproject.toml`, `environment.yml`, README) | Web API closed for TIGGE on 27 May 2026; ECDS with CDS-API-style client ([ECMWF](https://confluence.ecmwf.int/display/DAC/Decommissioning+of+ECMWF+Public+Datasets+Service)) | Rewrite requests for ECDS `tigge-forecasts`; `~/.cdsapirc`; monthly batches |
| `origin: dems`, `grid: 0.125/0.125`, `perturbed_numbers: 1/to/11` (`configs/maharashtra.yaml`) | ECDS uses `origin: ncmrwf`, word variable names, `leadtime_hour`, `area`; no grid or number keys; native 0.18°×0.12° ([costing API](https://ecds.ecmwf.int/api/retrieve/v1/processes/tigge-forecasts/costing)) | Drop grid/number; regrid locally if needed; count members in first GRIB |
| Events `monsoon_2025_aug` init 10–31 Aug; README example `--date 2025-08-28` | No NCMRWF (or IMD) TIGGE data in Aug 2025 ([constraints](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json)) | Make Sep 2025 the NCMRWF flagship; add a GEFS/ECMWF adapter for August |
| Lagged steps `12/to/252` (`shift_steps`) | NCMRWF lead times end at 240 h | Cap the lagged request at 240 h; day 10 has 12 members |
| Climate years 2018–2024 | v3 starts 11 Jun 2020, so 2018–19 contribute nothing for 2025 targets ([upgrades](https://confluence.ecmwf.int/spaces/TIGGE/pages/53523308/Model+upgrades)) | Download 2020–2024 only; mark the upgrade split verified |
| Mithuna-ENS "44 members" (KICKOFF 3.1) | MFS-ENS v4 is 22+1 members, 0.25°, in TIGGE from 1 Oct 2026 ([metadata](https://confluence.ecmwf.int/download/attachments/40109876/TIGGE_metadata_DEMS.20261001.xlsx?version=1&modificationDate=1792150409232&api=v2)) | Fix adapter notes; plan the 2027 climate gap |
| "Data is research-licensed" (KICKOFF 9) | Only NCMRWF/IMD are CC BY-NC; ECMWF/NCEP are CC BY ([licence](https://cds.climate.copernicus.eu/licences/tigge-licence)) | Use CC BY sources for any paid work order |
| Census 2011 / DataMeet taluka shapefiles (`paths.boundaries`) | DataMeet maps has no taluka layer; GADM has 8/16 ([datameet](https://github.com/datameet/maps); [GADM](https://gadm.org/license.html)) | OSM admin_level 6 + geoBoundaries ADM3 |
| Mahavedh "~2,065 stations" | 2,335 circle-level AWS ([Maharain](https://maharain.maharashtra.gov.in/)) | Update deck and KICKOFF |
| IMD gridded data via `imdlib` (final archive) | Final 2025 not published ([IMD Pune](https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html)) | `source='realtime'`; label as provisional |
| "Check against IMD's district warnings" | No public 2025 archive found ([IMD DW](https://mausam.imd.gov.in/responsive/districtWiseWarningGIS.php)) | Rebuild from press-release PDFs and news; request from IMD |
| 00–00 UTC rain days | IMD and Maharain days end 08:30 IST ([Maharain](https://maharain.maharashtra.gov.in/)) | Keep the flag for NCMRWF; use 03 UTC days for 3-hourly GEFS/IFS |

## Ranked action list

### Do these, in order

| # | Action | Why now | Key sources |
|---|---|---|---|
| 1 | Check the portal dashboard and registered email; contact the helpdesk (support@sevainnovationchallenge.in) for status and revised finale dates | A short-notice demo invitation is possible; the 7 Dec finale status is unknown | [Portal](https://sevainnovationchallenge.in/) |
| 2 | Create an ECDS account, accept the TIGGE licence, port `tigge.py` to the ECDS request keys, and fetch one NCMRWF date (2025-09-19, Maharashtra box) | Validates member count, grid and size before any bulk pull | [ECDS](https://ecds.ecmwf.int/datasets/tigge-forecasts?tab=download); [costing](https://ecds.ecmwf.int/api/retrieve/v1/processes/tigge-forecasts/costing) |
| 3 | Re-target `configs/maharashtra.yaml`: September 2025 as the NCMRWF flagship (inits about 12–22 Sep); fix the lagged 240 h cap and the README example date | The current August config and example cannot download | [Constraints](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json) |
| 4 | Bulk-download the NEPS-G v3 climate: May–Oct 2020–2024, rain + Tmax, monthly requests; precompute quantiles on Kaggle | Same model version as 2025; modest size | [Metadata](https://confluence.ecmwf.int/download/attachments/40109876/TIGGE_metadata_DEMS.20261001.xlsx?version=1&modificationDate=1792150409232&api=v2); [Kaggle](https://www.kaggle.com/docs/notebooks) |
| 5 | Build Nanded taluka polygons from OSM (16, `name:mr`), cross-check against geoBoundaries ADM3, and attach LGD codes | Unblocks aggregation, Marathi reasons and the map | [OSM](https://www.openstreetmap.org/relation/1991143); [geoBoundaries](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM3/) |
| 6 | Load IMD real-time rain for Jun–Sep 2025 with `imdlib`; pull IMERG Final daily for a Nanded box | Truth for scoring; tests real-time gaps early | [imdlib](https://imdlib.readthedocs.io/en/latest/Usage.html); [IMERG](https://www.earthdata.nasa.gov/data/catalog/ges-disc-gpm-3imergdf-07) |
| 7 | Run the full no-ML path on September: EFI/SOT → taluka colours → EN/MR reasons → review → CAP 1.2; score POD/FAR against the raw ensemble | This is the "technology maturity" evidence judges score | [DGIPR criteria](https://mahasamvad.in/216602/) |
| 8 | Reconstruct IMD's official warnings for Aug–Sep 2025 from press releases and news; email IMD for the district archive | Supports the "fewer false alarms than today" comparison | [IMD PR example](https://internal.imd.gov.in/press_release/20250831_pr_4262.pdf) |
| 9 | Add a GEFS adapter (dynamical.org Zarr) for August 2025, with its own model climate; show E1 Mukhed as a clearly labelled second-model case | Covers the headline flood without mixing climates | [dynamical GEFS](https://dynamical.org/catalog/models/noaa-gefs/); [GEFS reforecast](https://registry.opendata.aws/noaa-gefs-reforecast/) |
| 10 | Deploy on Streamlit Community Cloud with precomputed outputs only; keep a laptop-offline copy and a short video | Free hosting, but 2.7 GB RAM and it sleeps when idle | [Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app) |
| 11 | Hand-collect Maharain circle values for 3–5 event days; file a formal Mahavedh data request | Local-scale evidence the 0.25° grid cannot give | [Maharain](https://maharain.maharashtra.gov.in/); [Agrowon](https://agrowon.esakal.com/agro-special/nanded-flood-alert-24-circles-record-excess-rainfall-over-50000-hectares-crops-damaged-mj18) |
| 12 | Write the work-order implementation plan: named buyer, per-district cost, a real-time data path (not TIGGE), the Mithuna transition and a CC BY licence route | "Implementation capacity" and due diligence decide the work order | [Portal](https://sevainnovationchallenge.in/); [TIGGE licence](https://cds.climate.copernicus.eu/licences/tigge-licence) |
| 13 | Only after 7 works: the quantile-mapping and random-forest baselines, then a one-epoch U-Net timing test; TempestExtremes rain objects | "AI stays only if it wins" | [ibicus](https://ibicus.readthedocs.io/en/latest/getting_started/overview.html); [TempestExtremes](https://github.com/ClimateGlobalChange/tempestextremes) |

### Avoid these

| Avoid | Reason | Source |
|---|---|---|
| `ecmwf-api-client` / MARS for TIGGE | Closed for TIGGE since 27 May 2026 | [ECMWF](https://confluence.ecmwf.int/display/DAC/Decommissioning+of+ECMWF+Public+Datasets+Service) |
| Any NCMRWF or IMD-GEFS replay of August or about 17 May–16 June 2025 | No data in TIGGE | [Constraints](https://object-store.os-api.cci2.ecmwf.int/cci2-prod-catalogue/resources/tigge-forecasts/constraints_a0fda65f3b0ccaf4311a109d5673042969d9e2c39f5f8807bcd9d7400a8ff3d3.json) |
| Scoring one model against another model's climate, or pooling 2018–19 NEPS v2 into a 2025 climate | Turns model differences into false "extremes" | [Upgrades](https://confluence.ecmwf.int/spaces/TIGGE/pages/53523308/Model+upgrades) |
| Bulk raw GRIB from AWS | Global files only; terabytes per season | [ECMWF bucket](https://registry.opendata.aws/ecmwf-forecasts/) |
| GADM, or committing GADM files to the repo | 8/16 talukas; redistribution forbidden | [GADM](https://gadm.org/license.html) |
| Computing EFI inside the Streamlit app; Hugging Face Spaces for Streamlit | 2.7 GB RAM cap; Spaces now paid | [Streamlit](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app); [HF](https://huggingface.co/docs/hub/spaces-overview) |
| IndiaAI or PARAM for the prototype; relying on Colab free | Paid or slow approval; unpublished limits | [IndiaAI](https://compute.indiaai.gov.in/); [Colab FAQ](https://research.google.com/colaboratory/faq.html) |
| IMERG Early/Late, ERA5 rain or IMDAA as rain truth; comparing grid forecasts with the 206 mm point value | Wrong product or wrong spatial scale | [NASA GPM](https://gpm.nasa.gov/taxonomy/term/1417); [NDTV Marathi](https://marathi.ndtv.com/maharashtra/rain-big-news-mukhed-cloudburst-nanded-rain-news-calling-out-the-army-maharashtra-rain-alert-9107388) |
| India-wide basemaps that are not SoI-compliant | Government-hosted competition | [SoI guidelines](https://onlinemaps.surveyofindia.gov.in/GeospatialGuidelines.aspx) |

## Conclusion

The data gap pushes the project somewhere better. A single-model replay of the Mukhed cloudburst was never possible on NCMRWF data. A two-model replay, with NEPS-G for September and GEFS for August, each judged against its own model climate, turns VAYU-DRISHTI into what the KICKOFF already says it should be: a model-agnostic post-processing layer. It also gives the team a ready answer to the hardest question a government jury will ask: what happens when the input model changes or goes missing? NCMRWF's switch to Mithuna in October 2026 shows that this is a real operating condition, not a hypothetical.

The bigger risk is no longer technical. The pipeline fits on free laptops and notebooks. The award is a work order, not a trophy, and due diligence will check two things the prototype does not yet address. The first is a real-time data feed, since TIGGE is 48 hours late. The second is a licence that allows paid use, since NCMRWF's TIGGE data is non-commercial. A slide that names CC BY real-time sources, or an NCMRWF data agreement, alongside a named district buyer, will probably count for as much with this jury as any skill score from the replay.
