# Verification data for scoring 2025 heavy-rain and heatwave forecasts in Maharashtra / Nanded (June–September 2025)

Research date: 18 Dec 2026. Labels used below:
- **[OFFICIAL]**: confirmed directly from an official agency page that was fetched live during this research.
- **[DOCS]**: confirmed from official software or dataset documentation.
- **[REPORTED]**: from news media or secondary sources, not checked against official data.
- **[UNVERIFIED]**: background knowledge or a search snippet only. The page was not fetched, so confirm before relying on it.

---

## Q1. IMD gridded data (0.25° rainfall, 1° Tmax/Tmin) via imdlib / IMD Pune: is 2025 published, latency, download, registration?

### Takeaway
As of 18 Dec 2026, IMD Pune's official yearly archive pages still say **1901–2024 for 0.25° rainfall and 1951–2024 for 1° temperature**. That means the **final 2025 gridded year has not been published** (or at least the pages have not been updated to say so). For June–September 2025 the team should use IMD's **provisional real-time gridded data**: 0.25° rainfall and **0.5°** temperature, downloaded with `imdlib` using `source='realtime'` or `get_real_data()`. No registration is required.

### Cited Findings
- [OFFICIAL] IMD Pune's 0.25° rainfall NetCDF page reads "Data available for 124 years, 1901 to 2024". The grid is 135×129 points from 6.5N/66.5E to 38.5N/100E, and units are mm. Users must cite Pai et al. (2014). The page has a disclaimer and a contact address (cmagpune@gmail.com). It mentions no login. — [IMD Pune Rainfall 0.25 NetCDF](https://www.imdpune.gov.in/cmpg/Griddata/Rainfall_25_NetCDF.html)
- [OFFICIAL] IMD Pune's 1°×1° max temperature page says "(1951-2024)". The grid is 31×31 and the missing-value code is 99.9. The page warns that "Gridded data for the year 2008 and onwards are based on relatively less number of stations (around 180)". Users must cite Srivastava et al. (2009). — [IMD Pune Max Temp 1° Binary](https://www.imdpune.gov.in/cmpg/Griddata/Max_1_Bin.html)
- [DOCS] imdlib `load()` "contains complete years only. It starts in 1901 for rainfall and in 1951 for temperature. If a requested year is not published yet, an error is raised that suggests an earlier end year. More recent days are available as Real-time data." — [imdlib docs: Getting data](https://imdlib.readthedocs.io/en/latest/Usage.html)
- [DOCS] Real-time data: "IMD also publishes provisional daily real-time data for recent days. Rainfall is on the same 0.25° grid as the archive; temperature is on a 0.5° grid (archive: 1.0°)." Example call: `imd.load('rain', '2026-10-01', '2026-10-05', source='realtime')`. There is also an explicit example for July 2025: `imd.get_real_data('rain', '2025-07-01', '2025-07-10', file_dir)`. — [imdlib docs](https://imdlib.readthedocs.io/en/latest/Usage.html)
- [DOCS] imdlib also offers `'rain_gpm'` with `source='realtime'`, a GPM-based 0.25° rainfall product covering 30°S–40°N, 50°E–110°E. Days missing at IMD come back as NaN with a warning. — [imdlib docs](https://imdlib.readthedocs.io/en/latest/Usage.html)
- [DOCS] imdlib has built-in region tools: `data.region(district='Nanded')`, `data.clip(district=...)`, `spatial_mean()` (area-weighted), and `region(state='Maharashtra', by='district')`, which returns one column per district. It also has CWC basin and sub-basin clipping, for example `basin='Godavari'`, the basin Nanded lies in. — [imdlib docs](https://imdlib.readthedocs.io/en/latest/Usage.html)
- [DOCS] "IMD sometimes republishes a year with corrections". In that case use `imd.cache.clear('rain', YEAR)` and reload. — [imdlib docs](https://imdlib.readthedocs.io/en/latest/Usage.html)
- [OFFICIAL] IMD Pune publishes a monthly "Hydroclimate Rainfall Summary Bulletin" with June–September 2025 issues listed (Sep 25, Aug 25, Jul 25, Jun 25). It is a useful secondary check on monthly anomalies. — [IMD Pune CAUI SPI bulletin](https://www.imdpune.gov.in/caui/rainfall_summary/spi_bulletin.html)

### Inferences
- **Recommended primary rainfall truth for June–September 2025:** IMD real-time 0.25° gridded rainfall from imdlib. Nanded district spans roughly 18.3–19.9°N and 77.1–78.3°E, so it covers only about 4×5 grid cells at 0.25°. Rainfall at cloudburst scale, such as 206 mm at Mukhed (Q5), will be smoothed out at this resolution. Score at district or cell level, not at village level.
- **For heatwave verification:** real-time Tmax is on a 0.5° grid. Nanded is about 2–3 cells wide at that resolution, which is adequate for district-level heatwave scoring. Note that June–September is mostly not heatwave season in Marathwada. Heatwave cases will mostly fall in April–early June 2025, so the team should extend the verification window if heatwaves matter.
- The real-time files are provisional. When the final 2025 year appears, scores should be recomputed on it, or the report should say "verified against provisional IMD real-time analysis".
- The latency of the real-time product (how many days after the event it appears) is not stated in the docs fetched here. It does not matter for a 2025 hindcast.

### Gaps
- The IMD Pune real-time download page could not be fetched (`imdpune.gov.in/cmpg/Realtimedata/...` failed). Its exact date coverage and any gaps in June–September 2025 are therefore **not confirmed** beyond the imdlib docs. The team should test with `imd.load('rain','2025-06-01','2025-09-30',source='realtime')`.
- Whether IMD has placed final 2025 files on the server without updating the page text is unknown. Running `imd.load('rain', 2025)` will settle it, because the library raises an error if the year is not published.
- The licence is not stated on the pages beyond the citation requirement and disclaimer. Treat it as free for research with attribution.

---

## Q2. GPM IMERG (Early / Late / Final): 2025 availability, resolution, access, Final latency

### Takeaway
IMERG V07 is available for all of 2025 at **0.1° (about 10 km), half-hourly and daily**. The Final Run has a **minimum latency of about 3.5 months**, so June–September 2025 Final data has been out since early 2026. Access is free and needs a NASA Earthdata login (GES DISC). The same data is also in Google Earth Engine.

### Cited Findings
- [OFFICIAL] NASA GPM lists the IMERG Final Run as "1998 - Present (roughly 3.5 month latency from time of acquisition), Minimum Latency 3.5 Months, Spatial Resolution 10km / 0.1 Degree". — [NASA GPM IMERG Final](https://gpm.nasa.gov/taxonomy/term/1417)
- [OFFICIAL] The daily Final product is GPM_3IMERGDF V07, "GPM Level 3 IMERG Final Daily 10 x 10 km … derived from the half-hourly GPM_3IMERGHH". It is hosted at GES DISC. — [NASA Earthdata catalog GPM_3IMERGDF v07](https://www.earthdata.nasa.gov/data/catalog/ges-disc-gpm-3imergdf-07); [data.nasa.gov entry](https://data.nasa.gov/dataset/gpm-imerg-final-precipitation-l3-1-day-0-1-degree-x-0-1-degree-v07-gpm-3imergdf-at-ges-dis-13ed8)
- [OFFICIAL, from a dataset abstract snippet] "IMERG has three Runs with varying latencies … rapid-response applications (Early Run, 4-hour latency), same/next-day (Late Run) …" — [NCAR/UCAR IMERG V07 record (ADS)](https://ui.adsabs.harvard.edu/abs/2024ncar.data...18H/abstract)
- [UNVERIFIED snippet] Google Earth Engine catalog: `NASA/GPM_L3/IMERG_V07` is half-hourly and "available from 2000 to 2025" (snippet; the page was not fetched). — [GEE IMERG V07](https://developers.google.com/earth-engine/datasets/catalog/NASA_GPM_L3_IMERG_V07)
- [DOCS] For a quick alternative without an Earthdata login, imdlib's `'rain_gpm'` real-time product gives GPM-based 0.25° rainfall over India. — [imdlib docs](https://imdlib.readthedocs.io/en/latest/Usage.html)

### Inferences
- For a **fair forecast-warning skill score**, use IMERG **Final** (gauge-calibrated) as truth, not Early or Late. Early and Late are only useful for simulating "what an operational system could have seen in real time".
- At 0.1°, Nanded district is about 16×12 cells. That is finer than IMD's 0.25°, so IMERG can partly resolve the Mukhed/Mukramabad cell (Q5). Satellite products are known to underestimate short, intense convective bursts, so treat IMERG as a second truth source alongside IMD.
- Access paths that work on a laptop: (a) GES DISC OPeNDAP or the "Subset/Get Data" tool, cropped to a Nanded bounding box (about 18–20.2°N, 77–78.5°E), which gives small NetCDF files; (b) Python `earthaccess` with a free Earthdata account; (c) Google Earth Engine, free for non-commercial use, with no local download needed.

### Gaps
- The GES DISC landing page, the OPeNDAP URL pattern and the licence text were not fetched. NASA data is generally open with no restrictions (citation requested), but this was not confirmed on a page here.
- Exact Early and Late latencies for V07 (Late is usually about 12–14 hours) and whether 2025 had any outages were not confirmed.

---

## Q3. IMD district-wise warnings archive (colour codes) for Maharashtra / Nanded 2025; SACHET CAP archive; IMD daily district rainfall reports

### Takeaway
**No public, downloadable archive of IMD's daily district-level colour-coded warnings for 2025 was found.** IMD's DW Warnings page is a live GIS map with no date picker visible in the fetched content. The SACHET portal exposes a **live** CAP RSS feed only. Usable substitutes are IMD's **date-stamped national press releases**, which are archived as PDFs and give state or subdivision-level heavy-rain warnings including Marathwada, and **news reports** of orange and red alerts. The team may need to **reconstruct the 2025 "official warning" baseline** from these, or ask IMD Mumbai RMC directly.

### Cited Findings
- [OFFICIAL] IMD mausam site has "Warnings: Subdivisionwise | Districtwise" and "Nowcast: Districtwise | Stationwise" GIS pages, a Flash Flood Bulletin page and a Geospatial Services portal (imdgeospatial.imd.gov.in). The fetched DW Warnings page content showed only current products and no past-date archive. — [IMD DW Warnings](https://mausam.imd.gov.in/responsive/districtWiseWarningGIS.php)
- [OFFICIAL] IMD national press releases are archived as PDFs with date-coded URLs. For example, "Press Release Date: 31st August, 2025 Time of Issue: 1400 hours IST" is at `internal.imd.gov.in/press_release/20250831_pr_4262.pdf`. — [IMD press release 31 Aug 2025](https://internal.imd.gov.in/press_release/20250831_pr_4262.pdf)
- [OFFICIAL] SACHET (NDMA) is a CAP-based integrated alert system with alerts from IMD, CWC, INCOIS and FSI. It provides a "India CAP RSS Feed" at `sachet.ndma.gov.in/CapFeed` and "State wise CAP alert" views. No historical download was visible on the homepage (last updated 03 Dec 2026). — [SACHET](https://sachet.ndma.gov.in/)
- [OFFICIAL, IMD journal] A MAUSAM letter reports IMD CAP alert counts by year: 2022: 1,130 generated / 160 disseminated; 2023: 8,290 / 4,810; 2024: 21,220 / 15,430; 2025 (partial): 837 / 681. It also refers to an IMD CAP dashboard at sachetdashboard.ndma.gov.in. — [MAUSAM journal article](https://mausamjournal.imd.gov.in/index.php/MAUSAM/article/download/7118/5869/32853)
- [REPORTED] Media record IMD colour alerts for specific dates. For example, The Hindu's live blog reported an IMD "red alert" for Mumbai, Thane, Raigad and Palghar for 28 Sep 2025. — [The Hindu, 27 Sep 2025](https://www.thehindu.com/news/national/rainfall-prediction-imd-weather-forecast-andhra-pradesh-bay-of-bengal-odisha-live-september-27-2025/article70100811.ece)
- [OFFICIAL] IMD also has a station rainfall page and district- and state-wise rainfall distribution pages under mausam.imd.gov.in ("Station Rainfall | All India Districts · Performance Sheet · State-wise … District-wise Rainfall"). These are the "hydromet" daily district rainfall products. — [IMD Station Rainfall](https://mausam.imd.gov.in/responsive/rainfall_page_station_rainfall.php)

### Inferences
- To verify "**their forecast vs IMD's official warning**", the most feasible free route is:
  1. Download the June–September 2025 IMD press-release PDFs (date-patterned URLs) and parse the lines naming "Marathwada" or "Madhya Maharashtra" with dates and intensity (heavy / very heavy / extremely heavy).
  2. Add colour-code mentions from news for Nanded and Marathwada.
  3. Optionally email IMD Mumbai RMC or IMD Pune (cmagpune@gmail.com is the gridded-data contact) asking for the district warning archive for Nanded, June–September 2025.
- Subdivision-level IMD warnings (Marathwada) are coarser than district level, so comparisons should be made at the Marathwada subdivision scale where only press releases are available.
- IMD district-wise daily rainfall ("hydromet" or DRMS) pages may allow past-date selection, but this was not confirmed. If they do, they give **district-average observed rainfall** that can serve as a simple truth series for Nanded.

### Gaps
- No confirmed archive of IMD **district** warnings (colour-coded, day 1–5) for 2025 was found. The DW Warnings and Nowcast pages are GIS and JavaScript apps, and the scrape could not reveal whether they accept past dates.
- No confirmed SACHET historical download. sachetdashboard.ndma.gov.in was not fetched.
- IMD Mumbai RMC district-warning PDFs for 2025 were not located.
- It was not confirmed whether the IMD daily district rainfall reports for Nanded can be retrieved for past dates in 2025.

---

## Q4. Maharashtra Mahavedh AWS network (Skymet / state) and revenue-circle rainfall (Maharain): public access, granularity, 2025 availability

### Takeaway
The **Maharain portal (maharain.maharashtra.gov.in)** is the official public face of **Mahavedh**. It now cites **2,335 AWS at revenue-circle level**, run by Skymet under a build-own-operate PPP. The homepage shows only current-day state summaries. Deeper circle-wise and taluka-wise historical data appears to need menu navigation or a login, and bulk 2025 download was **not confirmed**. Circle-level 2025 figures for Nanded do appear in press reports (Agrowon), which shows the data exists. Two other free sources were found: the **National Water Data Portal (Maharashtra SW Dept hourly telemetry rainfall)** and **MahaHP (Hydrology Project, Nashik) raw rainfall data**.

### Cited Findings
- [OFFICIAL] Maharain homepage: "Mahavedh project is operationalised by the Government of Maharashtra (GoM) through Public Private Partnership with M/S Skymet Weather Services pvt.ltd. on Build, Own & Operate (BOO) mode. At present 2335 Automatic Weather Stations (AWS) have been installed at circle level." Data is used for "Disaster management and Allied services". Disclaimer: "the rainfall data is subjected to correction within 3 days." The page shows statewide normal, progressive and present-day rainfall cards and has a Login heading. — [Maharain](https://maharain.maharashtra.gov.in/)
- [OFFICIAL, snippet] An older Maharain page states: "Rainfall Data Source-Mahavedh AWS Grid. Data time -8.30 AM (Yesterday) to 8.20 AM (Today)." This is the standard 08:30 IST daily accumulation, matching IMD's convention. — [Maharain old-website redirect](https://maharain.maharashtra.gov.in/test/maharain/redirect_old_website.php)
- [REPORTED] Agrowon (Sakal) reported circle-level Nanded rainfall in 2025, including a cloudburst-level event in Sindgi circle and "24 circles record excess rainfall", with taluka values such as "नांदेड ६८.६०, बिलोली २४.६०, मुखेड ४२.५०, कंधार ३०.१०, लोहा ३८.२०, हदगाव १२१.३०" mm (snippet; exact date not confirmed). — [Agrowon](https://agrowon.esakal.com/agro-special/nanded-flood-alert-24-circles-record-excess-rainfall-over-50000-hectares-crops-damaged-mj18)
- [REPORTED] Earlier press describes Mahavedh AWS as installed at revenue-circle level for farmer-level information, and a report titled "As Mahavedh runs into rough weather…" points to operational problems. — [HW News](https://hwnews.in/news/national-news/automatic-weather-system-comes-boon-maha-farmers/41978/); [Simplicity](https://simplicity.in/v1/coimbatore/english/national/32320/tds-switching-plans-wizard)
- [OFFICIAL, snippet] The National Water Data Portal (India-WRIS / NWIC) lists a "Rainfall (Telemetry – Hourly) dataset, collected by the Maharashtra Surface Water Department". — [NWDP Climate group, Maharashtra SW](https://nwdp.nwic.gov.in/group/climate?organization=maharashtra-sw)
- [OFFICIAL, snippet] MahaHP (Chief Engineer, Planning & Hydrology, Nashik) publishes rainfall data with the caveat that it "is Raw data & should not be used to draw any inference". — [MahaHP Rainfall Data](https://www.mahahp.gov.in/DisplayRainfall.aspx?data=Rainfall)
- [OFFICIAL, snippet] The Krishna-basin RTDAS ("Automated Rainfall Stations of Krishna Basin", branded MAHAVEDH) is a public real-time page. It covers the Krishna and Bhima basins, **not** Nanded, which is in the Godavari basin. — [RTDAS Krishna Basin](http://103.215.166.155/RTDAS/)

### Inferences
- **Best ground truth at local scale for Nanded is Maharain circle data.** Nanded has about 90 revenue circles, giving roughly 10× IMD's 0.25° grid density. The workflow is: (1) check whether Maharain's public menus allow choosing district, circle and date for 2025; (2) if a login is required, file a request through the Maharashtra Agriculture Dept or the Nanded Collectorate (DDMA), or an RTI. For a hackathon, (3) **manually collect circle values for the 3–5 key event days** from the Maharain UI or from Agrowon and Lokmat reports. That is enough for event-based verification.
- Skymet owns the stations under BOO, so **licensing of bulk Mahavedh data is unclear**. Use it for verification only and cite "Maharain / Govt of Maharashtra".
- NWDP hourly telemetry, if it includes Godavari-basin gauges near Nanded, is a free and downloadable sub-daily check. Station coverage in Nanded was not confirmed.

### Gaps
- No confirmed public bulk-download or API for Mahavedh or Maharain historical data (2025). The scrape returned only the homepage, and the internal menu was JavaScript or login-gated.
- The "~2,065 AWS" figure in the brief could not be confirmed. The official page now says **2,335**.
- No mahavedh.com portal was found in search.
- NWDP station list and coverage for Nanded district were not checked.

---

## Q5. Documented 2025 Nanded flood and heavy-rain events (ground-truth event list)

### Takeaway
There are two well-documented Nanded events. The first is the **16–18 August 2025 Mukhed / Mukramabad cloudburst and floods**: about **206 mm** reported, Army and NDRF deployed, 6–7 deaths in Nanded by 19 August. The second is the **mid-to-late September 2025 Marathwada deluge**, with heavy rain reported for 19–22 September and Nanded named the worst-hit district for crop loss. Rain totals come mostly from media citing officials, so they need cross-checking against IMD, IMERG and Maharain values.

### Cited Findings
**Event A: 16–18 Aug 2025, Mukhed taluka (Nanded) cloudburst / flash floods**
- [REPORTED, quoting CM] NDTV Marathi (18 Aug 2025): a cloudburst in Mukhed, with Mukhed and Mukramabad affected and **206 mm** recorded. About 800 villages were affected, 226 people were rescued at Rawangaon, 5 were missing, 150 cattle were washed away, about 1 lakh ha of crops were damaged, and the Army was called in. Figures are attributed to CM Devendra Fadnavis. — [NDTV Marathi](https://marathi.ndtv.com/maharashtra/rain-big-news-mukhed-cloudburst-nanded-rain-news-calling-out-the-army-maharashtra-rain-alert-9107388)
- [REPORTED] ABP Majha (18 Aug 2025, 11:37 IST): cloudburst-like rain in Nanded, more than 100 people stranded, Army contingent dispatched. — [ABP Majha](https://marathi.abplive.com/news/nanded/nanded-heavy-rain-cloudburst-rain-in-nanded-more-than-100-people-stranded-army-contingent-dispatched-1377865)
- [REPORTED, quoting divisional revenue authorities] Times of India (20 Aug 2025): 11 rain deaths in Marathwada since 14 Aug, 7 of them in Nanded, the worst-affected district. 1,154 villages were disrupted, 500 cattle died, and kharif crops on more than 5.5 lakh ha across 17 districts were damaged. Army recovered 5 bodies at Hasnaal village, which was about 80% inundated. — [TOI](https://timesofindia.indiatimes.com/city/aurangabad/marathwada-rain-toll-rises-to-11-extensive-kharif-crop-loss-across-state/articleshow/123395162.cms)
- [REPORTED] Deshdoot: cloudburst at Mukhed and Rawangaon, six villages under water. — [Deshdoot](https://deshdoot.com/nanded-rain-heavy-rain-appears-mukhed-ravangaon-hits-with-cloudburst/)
- [REPORTED] Munsif Daily: Lendi river overflow in Mukhed taluka. — [Munsif Daily](https://munsifdaily.com/nanded-floods-claim-three-lives/)
- [REPORTED] iGrain: in the 24 hours over 16–17 Aug, 74 mm at Hingoli, **68 mm at Nanded** and 27 mm at Chhatrapati Sambhajinagar. — [iGrain](https://www.igrain.in/posts/heavy-rains-cause-damage-to-kharif-crops-in)
- [REPORTED] NewsMobile: eight dead in Nanded floods (a later count than TOI). — [NewsMobile](https://www.newsmobile.in/nation/eight-dead-in-nanded-floods-crops-ravaged-as-maharashtra-battles-torrential-rains/)

**Event B: September 2025 Marathwada floods (main spell about 19–22 Sep, plus a late-September spell)**
- [REPORTED, quoting state agriculture department] Down To Earth (about 25 Sep 2025): about 7 million acres of farmland affected between August and September. **Nanded, Beed, Solapur, Yavatmal and Buldhana** were worst affected. "Over 1.8 million acres of crops have been ravaged in Nanded district alone." A farmer quote dates submergence to "heavy rains between September 19 and 22". In September alone, losses covered 3.085 million acres statewide. — [Down To Earth](https://www.downtoearth.org.in/climate-change/maharashtras-drought-prone-regions-experience-deluge-as-extreme-rainfall-washes-7-million-acres-of-agricultural-land)
  - Caution: the same article says "Precipitation in the past two months has surpassed annual average rainfall by 109 per cent" and "Maharashtra received nearly 1,000 millimetres of rainfall between June and September". These statistics are ambiguous or inconsistent. Do not use them as truth values.
- [REPORTED] Devdiscourse (PTI-style): heavy rains in Marathwada, with Nanded reporting the highest death toll and crop destruction across lakhs of hectares. — [Devdiscourse](https://www.devdiscourse.com/article/science-environment/3641460-monsoon-mayhem-heavy-rains-claim-lives-and-crops-in-marathwada)
- [REPORTED] Mongabay India (Oct 2025): Marathwada, a historically dry region, saw unusually high rains causing floods and loss of lives, livelihoods and crops. — [Mongabay India](https://india.mongabay.com/2025/10/intense-rains-inundate-farms-in-region-known-for-droughts/)
- [REPORTED] Indian Express: for Nanded, "August was an exceptionally wet month". Most damage was in Marathwada, to soybean, cotton and tur. — [Indian Express](https://indianexpress.com/article/cities/pune/spells-of-heavy-rain-ruin-kharif-gains-for-farmers-10262597/)
- [REPORTED] The Hindu: IMD red alert for Konkan districts for 28 Sep 2025, during the late-September spell. — [The Hindu](https://www.thehindu.com/news/national/rainfall-prediction-imd-weather-forecast-andhra-pradesh-bay-of-bengal-odisha-live-september-27-2025/article70100811.ece)

### Inferences
- A minimal **event list for scoring**:
  - **E1:** 16–18 Aug 2025, Nanded (Mukhed / Mukramabad / Hasnaal), extreme rain of about 206 mm (local), with deaths.
  - **E2:** about 19–22 Sep 2025, Nanded and Marathwada, widespread heavy rain and crop loss.
  - **E3:** about 26–29 Sep 2025, a late-September Maharashtra-wide heavy-rain spell. Nanded impact is unconfirmed.
  
  Use IMD real-time gridded and IMERG Final data to set exact dates and amounts, then compute hits, misses and false alarms of the team's warnings for each day (for example, threshold ≥64.5 mm/day = IMD "heavy", ≥115.6 mm = "very heavy", ≥204.5 mm = "extremely heavy").
- The 206 mm figure is a **point or circle value**. A 0.25° IMD cell average will be much lower, so the team should verify against the same spatial support it forecasts.

### Gaps
- No official IMD or Govt of Maharashtra situation report (DDMA Nanded or the Relief & Rehabilitation Dept) with exact circle rainfall for 17–18 Aug or 19–22 Sep 2025 was fetched.
- The IMD daily press releases for 16–18 Aug and 18–23 Sep 2025 were not opened to check which warnings IMD issued for Marathwada on those dates.
- No PTI or The Hindu English article with the Mukhed rain total was fetched. The 206 mm value rests on NDTV Marathi quoting the CM.
- Heatwaves: no 2025 Nanded heatwave event documentation was collected. Heatwaves fall outside June–September for the most part.

---

## Q6. ERA5 / IMDAA reanalysis for 2025 as fallback truth

### Takeaway
**ERA5 fully covers 2025.** Preliminary ERA5T data appears about 5 days behind real time and is replaced by final ERA5 about 2 months later, so June–September 2025 is final. Access is free through the Copernicus CDS with a free account and the CDS API. ERA5 is a reasonable fallback for **Tmax (heatwave)** verification but a weak one for convective **rainfall** extremes. **IMDAA's 2025 availability was not confirmed.**

### Cited Findings
- [OFFICIAL] "Initial release data, i.e. data no more than three months behind real time, is called ERA5T." "Both for the CDS and MARS, daily updates for ERA5T are available about 5 days behind real time." "For the CDS, ERA5T data for a month is overwritten with the final ERA5 data about two months after the month in question." — [ECMWF ERA5 data documentation](https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation)
- [OFFICIAL] There was a known 2025 issue: at the start of 2025 a production problem meant many satellite observations were not used. ERA5T was rewritten for 1–6 January 2025, and consolidated ERA5 contains the corrected values. This does not affect June–September. — [ECMWF ERA5 data documentation](https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation)
- [OFFICIAL] ERA5 and recent ERA5T on the CDS disks "can be downloaded either from the relevant CDS download page or using the CDS API". — [ECMWF ERA5 data documentation](https://confluence.ecmwf.int/display/CKB/ERA5%3A+data+documentation)

### Inferences
- ERA5's native grid is about 0.25° (about 31 km). Its precipitation is a model forecast field, not an observation. Use it only as a tertiary rainfall truth. It is acceptable for 2 m Tmax when IMD real-time temperature data has gaps. ERA5-Land (about 9 km) is another option for 2 m temperature.
- For a laptop-only team, request only a Nanded bounding box with daily statistics (the "ERA5 daily statistics" or "single levels" dataset) to keep files small.

### Gaps
- The ERA5 licence text was not fetched. The page mentions terms and conditions that users "must" follow (attribution to Copernicus). The exact current licence name was not confirmed here.
- **IMDAA** (NCMRWF/IMD regional reanalysis, about 12 km): no source was fetched. From background knowledge (UNVERIFIED), IMDAA covered 1979 to about 2020 and was distributed through the NCMRWF RDS portal with registration. Whether it has been extended to 2025 is **unknown**, so do not plan on IMDAA for 2025.
- NCMRWF's operational analyses (NCUM) for 2025 were not investigated.

---

## Summary inventory (for the report writer)

| Dataset | 2025 status | Resolution | Latency | Access | Licence / registration | Confidence |
|---|---|---|---|---|---|---|
| IMD 0.25° gridded rainfall (final) | **Not published** (page says 1901–2024) | 0.25°, daily (08:30 IST) | About 1+ year | imdpune.gov.in or `imdlib` | Free, cite Pai et al. 2014, no login | OFFICIAL |
| IMD real-time gridded rainfall | Available (provisional) | 0.25° daily | Days | `imdlib` `source='realtime'` / `get_real_data` | Free, no login | DOCS |
| IMD 1° Tmax/Tmin (final) | **Not published** (1951–2024) | 1°, daily | About 1+ year | imdpune.gov.in or `imdlib` | Free, cite Srivastava 2009 | OFFICIAL |
| IMD real-time Tmax/Tmin | Available (provisional) | **0.5°** daily | Days | `imdlib` realtime | Free | DOCS |
| GPM IMERG V07 Final | Available | 0.1°, 30-min / daily | About 3.5 months | GES DISC (Earthdata login), OPeNDAP, GEE | Free, Earthdata account | OFFICIAL |
| GPM IMERG Early / Late | Available | 0.1° | About 4 h / about 12–14 h | Same | Same | OFFICIAL (Early) / UNVERIFIED (Late) |
| ERA5 / ERA5T | Final for June–September 2025 | About 0.25°, hourly | ERA5T about 5 days; final about 2 months | Copernicus CDS + API | Free CDS account | OFFICIAL |
| IMDAA | Unknown for 2025 | About 12 km | — | NCMRWF RDS | Registration | UNVERIFIED |
| Maharain / Mahavedh AWS | 2025 data exists (press cites circle values); bulk download unconfirmed | 2,335 revenue-circle AWS | Corrected within 3 days | maharain.maharashtra.gov.in (UI, partly login) | Unclear (Skymet BOO) | OFFICIAL (existence) |
| NWDP Maharashtra SW telemetry rainfall | Listed | Station, hourly | Not checked | nwdp.nwic.gov.in | Free portal | OFFICIAL snippet |
| MahaHP rainfall | Listed (raw data) | Station | Not checked | mahahp.gov.in | Raw-data caveat | OFFICIAL snippet |
| IMD district warnings (colour codes) archive | **No public archive found** | District | — | Live GIS only; request from RMC Mumbai | — | Gap |
| IMD press releases (subdivision warnings) | Archived PDFs, date-coded URLs | Subdivision (Marathwada) | Same day | internal.imd.gov.in/press_release/YYYYMMDD_pr_NNNN.pdf | Free | OFFICIAL |
| SACHET CAP | Live RSS only; historical not found | Polygon / district | Real time | sachet.ndma.gov.in/CapFeed | Free | OFFICIAL (live) |
