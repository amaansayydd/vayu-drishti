# VAYU-DRISHTI demo video: script and shot list

Seva First Innovation Challenge (Maharashtra), team Vimarsha. Target length **4–5 minutes**. If the
organisers gave a different limit, cut sections 5 and 7 first.

The evaluation criteria this video should answer: *technology maturity*, *implementation capacity* and
*possibility of actual use*. So show a working system on real 2025 data, scored against IMD, and say
plainly what is not done yet.

---

## Before you record (10 minutes)

1. Start the dashboard:
   ```bash
   uv run streamlit run dashboard/app.py
   ```
   If `data/outputs/replay/...` is missing, run `uv run vayu replay --event monsoon_2025_aug` first (~75 s).
2. Browser window **1440 px wide or more**, zoom 100 %, bookmarks bar hidden, other tabs closed.
   Do Not Disturb on, so no notifications appear in the recording.
3. Streamlit menu (⋮, top right) → Settings → choose **Light** or **Dark** and keep it. Light is easier to read
   on small screens; the maps have white backgrounds either way.
4. Reload the page right before recording, so no proposal is already approved.
5. Record with macOS **Cmd + Shift + 5** → "Record Selected Portion" → Options → your microphone.
6. Have a terminal ready with `uv run vayu replay --event monsoon_2025_aug` typed but not run (shot 6).
7. Do one silent dry run of the clicks below.

---

## Shot list and voice-over

### 1 · The problem (0:00–0:30), dashboard header visible
> "We are team Vimarsha. This is VAYU-DRISHTI, an early-warning tool for extreme rain, piloted in Nanded
> district. In August 2025, Nanded had its heaviest rain of the season. On the 29th, IMD's grid shows a
> district average of 126 mm, and 201 mm over Loha taluka. Global forecast models are run at about 25 km.
> At that scale they smear out this kind of rain and under-forecast it badly, so a simple millimetre
> threshold never raises an alarm."

### 2 · The idea (0:30–1:00), still on the header, or the "How it works" tab
> "Our idea: don't ask whether the model forecasts 115 mm. Ask whether the forecast is **unusual for this
> model** at this time of year. For every forecast we compare the 31 ensemble members with 3,844 past
> forecasts from the same model: the same lead time, within 15 days of the date, from 2021 to 2024. That
> gives the Extreme Forecast Index, the method ECMWF uses: 0 means normal, 1 means beyond anything in the
> model's own history."

### 3 · The forecaster's screen (1:00–2:15), tab "Forecaster review"
- Sidebar: **Model run 2025-08-14**, **Forecast day 1** (this is the default).
> "Here is the real forecast from 14 August 2025, as a duty forecaster would have seen it. Left: the EFI.
> All of Nanded is red, so the model is far wetter than usual. Middle: proposed IMD colours per taluka.
> Hadgaon and Himayatnagar are orange; most other talukas are yellow."
- Point at the first **ORANGE Hadgaon** card.
> "Every proposal comes with a plain reason. Here, 27 of 31 forecasts are above the model's own 90th
> percentile, and the EFI is 0.78."
- Click **IMD date shown → next date**. The right-hand map changes to 15 Aug.
> "And this is what IMD actually recorded: heavy rain in several talukas, 119 mm in Mudkhed. Note that the
> model itself only forecast about 38 mm. Against IMD's 64.5 mm threshold that raises nothing; the EFI raises a warning."
- Switch the language to **मराठी**.
> "Reasons are generated in Marathi as well, for district and taluka officials."
  *(Optional: read the first Marathi reason aloud.)*
- Switch back to **English**.

### 4 · Human in the loop → CAP alert (2:15–2:50)
- Click **Approve** on Hadgaon. Type a name in **Reviewing forecaster**. Open **Preview CAP XML** and scroll a little.
> "Nothing is sent automatically. The forecaster approves or rejects each proposal. Approved alerts are
> exported in CAP 1.2, the Common Alerting Protocol used by India's national alerting system, in English and
> Marathi. While this is a pilot, every alert is marked status Test."
- (Optional) Click the download button to show the zip.

### 5 · Did it see the other events? (2:50–3:30), tab "Event timeline"
> "Here is the whole month. Bars are IMD's observed rain; lines are the highest taluka EFI, forecast one,
> three and five days ahead. The EFI rises with each spell: 14 to 18 August, then 28 August. For the
> 18 August rain, the signal was already there five days ahead."
- Optional: in the **Taluka** box choose **Loha**.
> "For Loha, the 201 mm day was flagged only one day ahead. That is the honest limit of a 25 km global
> model, and it is why we are adding NCMRWF's ensemble and downscaling next."

### 6 · Verification (3:30–4:05), tab "Verification vs IMD"
> "We score every proposal against IMD's observed rainfall. On day 1, the fixed millimetre rule caught
> 0 of 30 heavy-rain taluka-days. Our EFI proposals caught 19 of 30. About half of the flags were false
> alarms, which is why a forecaster reviews each one. Then we froze the rules and tested other months: 3 of 4
> in September, but only 1 of 7 in June and July. It sees big spells better than small ones. On four
> earlier monsoons it caught 77 of 194, and GEFS's plain rain amounts did better, so that is what we change next."
- Optional, terminal: run `uv run vayu replay --event monsoon_2025_aug`.
> "A whole month of forecasts, for 10 days ahead and 16 talukas, re-runs in well under a minute on a student laptop.
> No GPU, only free and open data."

### 7 · What's next and close (4:05–4:40)
> "Next: use NCMRWF's finer 12 km ensemble to catch the smaller events we miss today; and run in shadow mode alongside IMD Mumbai and the
> Nanded district administration through one monsoon. VAYU-DRISHTI: a forecast that knows what is unusual,
> and says so in Marathi. Thank you."

---

## Numbers you can quote (August 2025 replay unless stated)

| Fact | Value |
|---|---|
| Forecast | NOAA GEFS, 31 members, 0.25° (~25 km), 10 days; 23 runs, 7–29 Aug 2025 |
| Model climate | 124 past runs × 31 members = **3,844** forecasts per grid cell and lead day (2021–24, ±15 days, 2025 held out) |
| Observations | IMD real-time 0.25° gridded rainfall, Jun–Sep 2025 (**provisional**), area-weighted per taluka |
| 14 Aug run, day 1 | 2 orange (Hadgaon EFI 0.78, 27/31 members above Q90; Himayatnagar 0.77), 11 yellow. GEFS mean ≤ 38 mm. IMD 15 Aug: district mean 53 mm, Mudkhed 119 mm |
| 18 Aug run, day 1 | 5 orange (Degloor, Kandhar, Loha, Mukhed, Naigaon; EFI 0.76–0.82). IMD 18 Aug: Degloor 82 mm (taluka mean), wettest cell 125 mm |
| 28 Aug run, day 1 | Mukhed orange (EFI 0.80, 29/31 members). IMD 29 Aug: district mean 126 mm, Loha 201 mm, wettest cell 252 mm |
| Day-1 verification (±1 day) | Fixed mm rule: **0 / 30**. EFI proposals: **19 / 30** heavy-rain taluka-days, false-alarm ratio 0.53 |
| Later tests, day 1, same rules | September: **3 / 4** caught, 13 of 16 warnings false. June–July (untouched): **1 / 7** caught. All three periods: **23 / 41** |
| EFI vs bias-corrected mm rule, two tests, day 1 | Both caught **4 / 11**; false warnings 14 (EFI) vs 44, mostly one wet spell (22–26 July). Ranking of days: not shown to differ |
| Largest test: 2021–24, day 1 | 194 heavy-rain taluka-days. EFI caught **77**, 190 false. Plain mean rain, cut to as many warnings, caught **116**, 142 false |
| Runtime | September ≈ 20 s, June–July (67 runs) ≈ 40 s on a laptop, four cores |

## Do not say

- That it is operational, or that IMD uses it. It is a prototype in shadow mode.
- "19 of 30" on its own. Always add 3 of 4 (September) and 1 of 7 (June–July).
- That the EFI beats millimetre forecasts in general. It beats a fixed 64.5 mm rule. Against a
  bias-corrected rule it is not shown to be better, and GEFS's plain mean rain ranks days as well as the EFI.
- That the NCMRWF replay is done. It is not run yet; every result here is from NOAA GEFS.
- That the colour thresholds are validated. They were chosen on August and did poorly on June–July.
- That the forecast "predicted 201 mm". It flagged *unusual* rain one day ahead; GEFS itself forecast ~45 mm.
- That IMD's date stamp is confirmed. Every season points to the day the 24 h ends, but IMD has not confirmed it, so matches use ±1 day.
- That the EFI gives fewer false warnings, or is better because it knows the season. 2025 hinted at that; 2021–24 showed the opposite.
- That district warnings almost always come true. 8 of 8 did in 2025, but only 13 of 36 in 2021–24.

## Credits to show (end card or description)

Forecasts: NOAA GEFS via dynamical.org (CC BY 4.0). Observations: India Meteorological Department real-time
gridded rainfall (provisional). Taluka boundaries © OpenStreetMap contributors (ODbL). EFI method: ECMWF
(Lalaurette 2003).

The Marathi reason text has not yet been reviewed by a native speaker; have someone read it before
recording if you will show it on screen for long.
