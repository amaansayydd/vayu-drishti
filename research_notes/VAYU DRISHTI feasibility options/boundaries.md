# Administrative boundary polygons for Maharashtra / Nanded (districts, talukas, revenue circles, Marathi names)

Research date: 18 Dec 2026. Several facts below were checked directly by downloading the data (geoBoundaries API, GADM 4.1 JSON, DataMeet village GeoJSON, OSM Overpass, LGD mirror manifest). Those checks are marked "(checked by download, 18 Dec 2026)". The source link given with them is where the data comes from.

## 1. Which free boundary datasets exist, and how do they compare (vintage, format, accuracy)?

### Takeaway
For Nanded talukas, three free sources hold all 16 current talukas: **OpenStreetMap** (admin_level 6, with Marathi `name:mr` tags), **geoBoundaries gbOpen IND ADM3** (LGD-based, about 2018), and **DataMeet village boundaries** (Census 2001 codes, which can be merged into talukas). **GADM 4.1 is out of date for Nanded.** It has only 8 talukas, some names are misspelt, and its licence does not allow redistribution. DataMeet's main `maps` repo has districts but no taluka layer.

### Cited Findings

**geoBoundaries (gbOpen, India)**
- ADM3 (sub-districts): source "Pathways Data Pvt. Ltd., lgdirectory.gov.in". Year represented: 2018. Licence: ODbL 1.0. 6,836 units. Source updated 19 Jan 2023. Build date 6 Nov 2026 — [geoBoundaries API IND/ADM3](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM3/) (checked by download, 18 Dec 2026)
- ADM2 (districts): same source (Pathways Data, LGD). Year represented: 2021. ODbL 1.0. 736 units — [geoBoundaries API IND/ADM2](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM2/)
- ADM1 (states): source "DataMeet India community". Year 2011. Licence CC BY 2.5 IN. 36 units — [geoBoundaries API IND/ADM1](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/)
- In the ADM3 GeoJSON (about 106 MB), all 16 Nanded talukas are present when filtered by location: Nanded, Ardhapur, Mudkhed, Bhokar, Umri, Hadgaon, Himayatnagar, Kinwat, Mahoor, Kandhar, Loha, Mukhed, Deglur, Biloli, "Naigaon (Khairgaon)", Dharmabad. Each feature has only `shapeName`, `shapeID`, `shapeGroup` and `shapeType`. There is **no district name, no LGD code and no Marathi name**, so the district must be added by a spatial join with ADM2 — [geoBoundaries ADM3 GeoJSON](https://www.geoboundaries.org/data/snapshots/1c423398df24ddf6e730b116567d2181c9782778d0459c3f3b76ca2f9f12b6bc/gbOpen/IND/ADM3/geoBoundaries-IND-ADM3.geojson) (checked by download)
- Neighbouring Telangana appears with its post-2016 mandals (for example Nizamabad North/South/Rural, Mendora, Mosara). This supports a vintage later than 2016 — same file (checked by download)

**GADM 4.1**
- In the India level-3 file, Nanded has only **8** units: Bhokar, Biloli, "Diglur", Hadgaon, "Kandahar", Kinwat, "Mukher", Nanded. All are `TYPE_3 = Taluk` and `NL_NAME_3 = NA`, so there are no Marathi names. Maharashtra has 36 districts in level 2, using old spellings such as "Bid", "Garhchiroli" and "Raigarh" — [GADM 4.1 gadm41_IND_3.json.zip](https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_IND_3.json.zip) (checked by download)
- Licence: "freely available for academic use and other non-commercial use. Redistribution or commercial use is not allowed without prior permission". Maps made with it may be published in academic articles — [GADM licence](https://gadm.org/license.html)

**DataMeet (community-created)**
- The `datameet/maps` repo has Country, States, Districts (Census 2001 and Census 2011 shapefiles), Survey-of-India index maps, and assembly and parliamentary constituencies. **It has no sub-district/taluka layer** — [datameet/maps repo tree](https://github.com/datameet/maps) (checked through the GitHub API)
- Repo default licence: "Unless explicitly stated, all datasets in this repository is shared under CC BY 4.0", with an attribution example — [datameet/maps README](https://github.com/datameet/maps/blob/master/README.md)
- The district map is built from taluk boundaries (GeoCommons and Bhuvan GeoServer), with names from the Census 2011 Administrative Atlas. Licence CC BY 2.5 India — [Districts README](https://github.com/datameet/maps/blob/master/Districts/README.md)
- DataMeet warns: "Data is not perfect there as many errors both in data and boundaries" — [projects.datameet.org/maps](https://projects.datameet.org/maps/)
- **Indian Village Boundaries, Maharashtra**: marked "Complete". 48,108 villages and towns. Split into mh1.geojson and mh2.geojson (about 69 MB and 79 MB). Licence ODbL. "Forest areas and gaps are removed from geojson" — [DataMeet MH village boundaries](https://projects.datameet.org/indian_village_boundaries/mh/)
- Attributes are `SUB_DIST`, `DISTRICT`, `STATE`, `TYPE`, `NAME`, `CEN_2001`, so villages carry **Census 2001** codes. All 16 Nanded talukas appear as `SUB_DIST` values, for example Kinwat 177 villages, Hadgaon 162, Mukhed 150, Kandhar 130, Deglur 116, Nanded 109 and Mahur 85 (counted by location in a rough box) — [mh1.geojson](https://github.com/datameet/indian_village_boundaries/raw/master/mh/mh1.geojson) (checked by download)

**OpenStreetMap**
- Nanded district is relation 1991143 at `admin_level=5`, `name:mr` = नांदेड जिल्हा, wikidata Q692389 — [OSM relation 1991143](https://www.openstreetmap.org/relation/1991143) (checked through Overpass)
- It has exactly **16 `admin_level=6` taluka relations** (IDs 10340187–10340202). Each has `name:mr` and a wikidata ID. There is **no `admin_level=7/8` revenue-circle level**, and no LGD code tags were found — [Overpass API](https://overpass-api.de/api/interpreter) (checked by query, 18 Dec 2026)
- DataMeet's own `Country/india-osm.geojson` is marked ODbL — [datameet Country README](https://github.com/datameet/maps/blob/master/Country/README.md)

**LGD (Local Government Directory)**
- LGD calls itself the "Unified and Authoritative Directory of Land Regions/Revenue, Rural and Urban Local Governments" and has a Download Directory page — [lgdirectory.gov.in](https://lgdirectory.gov.in/); [Download Directory](https://lgdirectory.gov.in/downloadDirectory.do)
- A community mirror (ramSeraph) publishes daily Parquet/CSV snapshots without the site's captcha. The source dates are 7–18 Dec 2026 — [ramseraph LGD open data](https://ramseraph.github.io/opendata/lgd/)
- The sub-district report has **7,112 rows** (observed 8 Dec 2026). Columns: sub-district code, version, sub-district name, district code and name, state code and name, Census 2001 code, Census 2011 code. **There is no local-language name column** — [subdistricts manifest](https://ramseraph.github.io/opendata/lgd/data/subdistricts.4efd20d65ae079ac.json)
- An older mirror (planemad) was last updated Dec 2022 and points to ramSeraph for current data — [planemad/india-local-government-directory](https://github.com/planemad/india-local-government-directory)

**MRSAC / Bhuvan / Survey of India**
- MRSAC's public ArcGIS server lists folders `admin2019`, `mhuid`, `smart_village` and others. The public `Admin_2019` MapServer has only one layer, "MHSTATEPO" (the state outline). The `admin2019` folder returns "Token Required". `mhuid/Revenue_Department` and `mhuid/Land_Record_Department` exist as services — [gsc.mrsac.org.in services](https://gsc.mrsac.org.in/server/rest/services?f=json) (checked by query)
- The National Water Data Portal lists a "Village Boundary of Maharashtra" resource — [NWDP](https://nwdp.nwic.gov.in/hi/dataset/village-boundary/resource/afccc9c4-8d93-48ae-885c-2936434aa671)

### Inferences
- **Best combination for the demo:**
  - Use the **OSM admin_level 6 polygons for Nanded talukas** (current, Marathi names included, ODbL).
  - Add LGD codes by matching names (watch spelling: Mahur/Mahoor, Umri/Umari, Deglur/Degloor, Naigaon/"Naigaon (Khairgaon)").
  - Cross-check against geoBoundaries ADM3.
- **For a Maharashtra-wide taluka layer**, use geoBoundaries ADM3 (LGD-based, ODbL) spatially joined to ADM2. OSM coverage of every Maharashtra taluka was not checked.
- **DataMeet villages** are the only free source that could be merged into talukas *or* into custom revenue circles. However, their Census 2001 codes predate later village and taluka changes.
- **Avoid GADM** for Nanded. It has 8 of 16 talukas, misspelt names, and terms that forbid redistribution.
- geoBoundaries ADM3 has 6,836 units and LGD now has 7,112 sub-districts. This gap suggests geoBoundaries misses some newer sub-districts across India, though not in Nanded.

### Gaps
- Bhuvan (bhuvan.nrsc.gov.in): I could not confirm whether taluka boundaries are free to download or which terms apply (WMS viewing vs. download). Not fetched.
- The Survey of India Online Maps Portal and Bharatmaps: I did not check whether a district or sub-district boundary layer is free to download.
- Positional accuracy (vertex offsets, slivers) of OSM vs. geoBoundaries vs. DataMeet for Nanded was not measured.
- Coverage of OSM admin_level 6 across all 36 Maharashtra districts was not counted.

## 2. Licence terms, and can a student hackathon demo use and display them?

### Takeaway
OSM (ODbL), geoBoundaries ADM2/ADM3 (ODbL), DataMeet `maps` (CC BY 4.0 / CC BY 2.5 IN) and DataMeet villages (ODbL) all allow use, display and redistribution with attribution. ODbL also requires that a derived database be shared under ODbL if it is published. GADM allows non-commercial academic use but **forbids redistribution**, so a GitHub repo that bundles GADM files would break its terms.

### Cited Findings
- GADM: "freely available for academic use and other non-commercial use. Redistribution or commercial use is not allowed without prior permission." — [GADM licence](https://gadm.org/license.html)
- geoBoundaries IND ADM3 and ADM2: "Open Data Commons Open Database License 1.0". ADM1: "Creative Commons Attribution 2.5 India" — [geoBoundaries API ADM3](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM3/); [ADM1](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/)
- DataMeet maps: CC BY 4.0 unless stated otherwise; Districts README: CC BY 2.5 India — [README](https://github.com/datameet/maps/blob/master/README.md); [Districts README](https://github.com/datameet/maps/blob/master/Districts/README.md)
- DataMeet villages: "licensed under the ODbl license" — [DataMeet MH villages](https://projects.datameet.org/indian_village_boundaries/mh/)
- DataMeet Country files: `india-composite.geojson` is CC0; `india-soi.geojson` is "CC-by-sa 2.5 / ODbL"; `india-osm.geojson` is ODbL — [Country README](https://github.com/datameet/maps/blob/master/Country/README.md)
- India's 2021 geospatial guidelines say data collected with public funds (except classified data) should be available to Indian entities. They also direct SoI and other agencies to "simplify procedures, revise/abolish various forms/licenses" — [SoI Geospatial Guidelines](https://onlinemaps.surveyofindia.gov.in/GeospatialGuidelines.aspx)

### Inferences
- For a Streamlit demo, show an attribution line such as "© OpenStreetMap contributors (ODbL); geoBoundaries (ODbL, source LGD/Pathways Data); DataMeet (CC BY 4.0 / ODbL)".
- If the team publishes a cleaned Nanded taluka GeoJSON built from OSM or geoBoundaries, ODbL share-alike means that file must also be released under ODbL.
- Load GADM only at runtime for comparison, if at all. Do not commit it to the repo.

### Gaps
- I did not find an explicit licence statement for the LGD website itself, such as the Government Open Data Licence – India. The ramSeraph mirror page did not state one. Check data.gov.in (GODL-India) if the team needs LGD codes with a formal licence.
- I did not fetch the full ODbL text. The share-alike reading above is general knowledge of ODbL, not quoted from it.

## 3. How many talukas does Nanded have today, and do the datasets match? Are there revenue-circle boundaries?

### Takeaway
Nanded has **16 talukas**, according to the Collectorate website. OSM, geoBoundaries ADM3 and DataMeet villages all show 16; GADM shows 8. Nanded has about **93 revenue circles** after a reorganisation that added 14 (date not confirmed). Maharashtra's Mahavedh network has 2,335 automatic weather stations at circle level. I found **no free, downloadable revenue-circle polygons**.

### Cited Findings
- "There are Sixteen Taluka's in the District": Nanded, Ardhapur, Bhokar, Mudkhed, Biloli, Naigaon, Degloor, Mukhed, Dharmabad, Umari, Hadgaon, Himayatnagar, Kandhar, Loha, Kinwat, Mahur — [Nanded Collectorate, Tehsil page](https://nanded.gov.in/en/tehsil/)
- OSM: 16 admin_level 6 relations under Nanded — [Overpass query](https://overpass-api.de/api/interpreter) (checked by query)
- geoBoundaries ADM3: all 16 present — [geoBoundaries ADM3](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM3/) (checked by download)
- GADM 4.1: only 8 — [GADM 4.1 IND level 3](https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_IND_3.json.zip) (checked by download)
- Revenue circles: Agrowon reports that after reorganisation Nanded gained 14 new revenue circles, bringing the total to 93. This comes from a search snippet; the article date was not checked — [Agrowon (eSakal)](https://agrowon.esakal.com/mukhya-batamya/agriculture-news-marathi-inauguration-14-revenue-boards-nanded-district-39713)
- Mahavedh (Government of Maharashtra and Skymet, public-private partnership): "2335 Automatic Weather Stations (AWS) have been installed at circle level". Rainfall data "is subjected to correction within 3 days" — [Maharain portal](https://maharain.maharashtra.gov.in/)
- MRSAC's public admin layer shows only the state outline; the `admin2019` folder needs a token — [MRSAC GIS server](https://gsc.mrsac.org.in/server/rest/services/Admin_2019/MapServer?f=json)
- OSM has no admin_level 7/8 (circle) boundaries inside Nanded — [Overpass](https://overpass-api.de/api/interpreter) (checked by query)

### Inferences
- **The safe level for aggregation is the taluka.** For circle-level output, there are two options:
  - (a) Build circle polygons by merging DataMeet village polygons, if a village-to-revenue-circle list can be found (likely from Maharashtra revenue or Mahabhulekh records; not verified).
  - (b) Use **Mahavedh circle AWS points** with Voronoi/Thiessen polygons clipped to taluka boundaries as an approximate stand-in. Label it clearly as approximate.
- Census 2001-coded villages may not reflect the circle reorganisation, so any derived circle polygons are approximate.

### Gaps
- No official, free source of revenue-circle polygons was found. MRSAC and Mahavedh may hold them but did not expose them publicly.
- The list of Nanded's 93 circles and the date of the reorganisation were not confirmed from a primary government source.
- Whether Maharain or Mahavedh station coordinates can be downloaded publicly was not checked (much of the portal needs a login).

## 4. Sources of Marathi names for districts and talukas

### Takeaway
**OSM `name:mr` tags** are the easiest machine-readable source. All 16 Nanded talukas and the district have them, plus wikidata IDs that link to Marathi Wikipedia labels. The Nanded Collectorate site has a Marathi version for manual checking. The LGD sub-district report checked here **has no local-language name column**.

### Cited Findings
- OSM `name:mr` for Nanded talukas: नायगाव (खैरगाव), बिलोली, धर्माबाद, देगलूर, मुखेड, कंधार, लोहा, नांदेड, उमरी, अर्धापूर, मुदखेड, भोकर, हदगाव, हिमायतनगर, किनवट, माहूर. District: नांदेड जिल्हा — [Overpass API](https://overpass-api.de/api/interpreter) (checked by query, 18 Dec 2026)
- Every OSM taluka relation has a wikidata ID (for example Kinwat Q24911593, Mahoor Q24911597, Nanded taluka Q19808291) — same query
- The Nanded Collectorate site has a Marathi (`hreflang="mr"`) version of the Tehsil page — [nanded.gov.in Marathi tehsil page](https://nanded.gov.in/%e0%a4%a4%e0%a4%b9%e0%a4%b8%e0%a5%80%e0%a4%b2/)
- LGD sub-district dump columns are English names and codes only — [ramseraph subdistricts manifest](https://ramseraph.github.io/opendata/lgd/data/subdistricts.4efd20d65ae079ac.json)
- ramSeraph publishes "Wikidata reports" that reconcile LGD records to Wikidata — [ramseraph LGD](https://ramseraph.github.io/opendata/lgd/)
- GADM `NL_NAME_3` is "NA" for Nanded — [GADM 4.1](https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_IND_3.json.zip) (checked by download)

### Inferences
- **Recommended path:** OSM `name:mr` → check against Wikidata Marathi labels → check by eye against the Marathi page on nanded.gov.in. This gives a reliable 16-row English–Marathi–LGD code lookup table to keep in the repo.
- The LGD-to-Wikidata matches from ramSeraph could link LGD codes to Wikidata and from there to Marathi labels.

### Gaps
- I could not confirm whether the LGD website itself stores a "local language name" for sub-districts (some LGD entity forms reportedly do). The downloaded report did not include it.
- Census 2011 Marathi-language tables were not checked.

## 5. India's official map depiction rules (if the demo shows an India outline)

### Takeaway
Under the 2021 Geospatial Guidelines, **SoI published maps or SoI digital boundary data are the standard** for political maps of India (national, state and other boundaries). Others "may publish such maps that adhere to these standards". For a Nanded or Maharashtra-only demo, the simplest course is not to show an India outline at all. If one is needed, use an SoI-derived outline (for example DataMeet `india-soi.geojson` or `india-composite.geojson`) rather than default global basemaps.

### Cited Findings
- "For political Maps of India of any scale including national, state and other boundaries, SoI published maps or SoI digital boundary data are the standard to be used, which shall be made easily downloadable for free and their digital display and printing shall be permissible. Others may publish such maps that adhere to these standards." Also: "Any violation of these guidelines will be dealt with under the applicable laws." — [SoI Geospatial Guidelines](https://onlinemaps.surveyofindia.gov.in/GeospatialGuidelines.aspx)
- The 15 Feb 2021 guidelines replaced conflicting parts of the National Map Policy 2005 and the 2016 publication instructions. They removed prior-approval and licence requirements, subject to a "negative list" — [JSA Law summary](https://www.jsalaw.com/tag/geospatial-data/) (secondary source)
- The National Geospatial Policy 2022 is listed on the SoI website — [SoI NGP 2022](https://surveyofindia.gov.in/pages/national-geospatial-policy-2022)
- DataMeet `india-composite.geojson` is described as matching the "Official boundary of India as per the Survey of India". It is built from LSIB, Alhasan Systems and Natural Earth data, licensed CC0. `india-soi.geojson` is dissolved from Census 2011 / SoI district data — [DataMeet Country README](https://github.com/datameet/maps/blob/master/Country/README.md)

### Inferences
- Common web basemap tiles (OSM standard tiles, Esri, Carto) and global datasets may show disputed areas differently from SoI. Showing them at India scale in a Maharashtra government hackathon could draw criticism.
- **Zoom the map to Maharashtra or Nanded**, or overlay the SoI-compliant outline.

### Gaps
- I did not confirm the exact download URL or format of SoI's free "digital boundary data" on onlinemaps.surveyofindia.gov.in (it may need registration).
- I did not check whether any law with criminal penalties for wrong depiction is currently in force. Only the guidelines text was verified.
