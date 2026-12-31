# VAYU-DRISHTI demo video: script and shot list

Seva First Innovation Challenge (Maharashtra), team Vimarsha. Target length **4–5 minutes**. If the
organisers gave a different limit, cut section 5 first, then shorten 8.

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
> "Our idea: learn what this model's numbers really mean. We took four monsoons of its past forecasts, 2021 to 2024, and
> compared them with the rain IMD measured. When the model says 32 mm or more for a taluka tomorrow, really heavy rain
> followed about 4 times in 10. So that is where our yellow starts. Beside it we show the Extreme Forecast Index, the method ECMWF uses: how
> unusual is this forecast for this time of year?"

### 3 · The forecaster's screen (1:00–2:15), tab "Forecaster review"
- Sidebar: **Model run 2025-08-14**, **Forecast day 1** (this is the default).
> "Here is the real forecast from 14 August 2025, as a duty forecaster would have seen it. Top left: the model's forecast rain.
> Top right: our proposed IMD colour for each taluka. Seven are yellow. Bottom left: how unusual it is. All red, so far wetter than
> normal for mid-August."
- Scroll to the **YELLOW Mudkhed** card.
> "Every proposal comes with a plain reason. For Mudkhed: the average forecast is 35 mm, and 18 of 31 forecasts give at least 32.
> And it is honest about itself: in past seasons, heavy rain followed about 3 in 10 proposals like this."
- Scroll up and click **IMD date shown → next date**. The observed-rain map changes to 15 Aug.
> "And this is what IMD recorded: 119 mm in Mudkhed. IMD's 64.5 mm limit, applied straight to this model, would have
> raised nothing."
- Switch the language to **मराठी**.
> "Reasons are generated in Marathi as well, for district and taluka officials."
  *(Optional: read the first Marathi reason aloud.)*
- Switch back to **English**.

### 4 · Human in the loop → CAP alert (2:15–2:50)
- Click **Approve** on Mudkhed. Type a name in **Reviewing forecaster**. Open **Preview CAP XML** and scroll a little.
> "Nothing is sent automatically. The forecaster approves or rejects each proposal. Approved alerts are
> exported in CAP 1.2, the Common Alerting Protocol used by India's national alerting system, in English and
> Marathi. While this is a pilot, every alert is marked status Test."
- (Optional) Click the download button to show the zip.

### 5 · Did it see the other events? (2:50–3:30), tab "Event timeline"
> "Here is the whole month. Bars are IMD's observed rain; lines are our forecast, one, three and five days ahead. The model
> always forecasts too little, but it rises with each spell. For 18 August, the signal was already there five days ahead."
- Optional: in the **Taluka** box choose **Loha**.
> "For Loha's 201 mm day the model gave only 30 mm, just under our yellow line, so we missed it. That is the honest limit of a
> 25 km global model, and it is why we want NCMRWF's finer ensemble next."

### 6 · Verification (3:30–4:05), tab "Verification vs IMD"
> "We score every proposal against IMD's observed rainfall. We first built this on the Extreme Forecast Index. Then we tested it on
> four more monsoons, 194 heavy-rain cases, and found that plain forecast rain did better: 118 caught against 77, with the
> same number of false warnings. So we switched. Then we fixed our method in public and tested it on 2026. Both rules caught all
> 14 heavy-rain cases, but ours gave more false warnings, so we lowered the success rates we quote and are testing again.
> About 6 in 10 warnings are still false, which is why a forecaster reviews each one."
- Optional, terminal: run `uv run vayu replay --event monsoon_2025_aug`.
> "A whole month of forecasts, for 10 days ahead and 16 talukas, re-runs in well under a minute on a student laptop.
> No GPU, only free and open data."

### 7 · It runs live (4:05–4:25), sidebar "Live forecast (newest GEFS run)"
- Open it once before recording, so it is already loaded (it stays ready for 30 minutes).
> "And this is not only the past. This is today's forecast, for the next ten days, taluka by taluka. It is winter, so Nanded is dry and
> everything is green, as it should be. From June, the same page would show the monsoon as it comes."

### 8 · What's next and close (4:25–5:00)
> "Next: use NCMRWF's finer 12 km ensemble to catch the smaller events we miss today; and run in shadow mode alongside IMD Mumbai and the
> Nanded district administration through one monsoon. VAYU-DRISHTI: warnings that say how far
> you can trust them, in Marathi. Thank you."

---

## Numbers you can quote (August 2025 replay unless stated)

| Fact | Value |
|---|---|
| Forecast | NOAA GEFS, 31 members, 0.25° (~25 km), 10 days; 23 runs, 7–29 Aug 2025 |
| Model climate | 124 past runs × 31 members = **3,844** forecasts per grid cell and lead day (2021–24, ±15 days, 2025 held out) |
| Observations | IMD real-time 0.25° gridded rainfall, Jun–Sep 2025 (**provisional**), area-weighted per taluka |
| Colour cut-offs (GEFS mean rain) | Yellow 32 / 25 / 23 mm on days 1 / 2 / 3, orange 44 / 33 / 29. Learned on 2021–24. No red |
| 14 Aug run, day 1 | 7 yellow: Hadgaon 38 mm, Himayatnagar 37, Bhokar 36, Ardhapur 35, Mudkhed 35, Dharmabad 33, Nanded 32. IMD 15 Aug: Mudkhed 119 mm, Ardhapur 71; the south (Degloor 86, Loha 82, Kandhar 79) was missed |
| 18 Aug run, day 1 | 5 orange (Mukhed and Degloor 55 mm, Kandhar 52, Biloli 45, Naigaon 44), 11 yellow. IMD 18 Aug: Degloor 82 mm |
| 28 Aug run, day 1 | Mukhed orange (45 mm), Degloor and Kandhar yellow. IMD 29 Aug: 14 talukas had heavy rain, Loha 201 mm (stayed green, forecast 30 mm) |
| **Largest test: 2021–24, day 1**, each year held out | **118 of 194** caught, 307 warnings, 190 false (62 %). Old EFI rule: 77 caught, 255 warnings, 190 false |
| All 2025, day 1 | **19 of 41** caught, 42 of 61 warnings false (Aug 16/30, Sep 3/4, Jun–Jul **0/7**). Old EFI rule: 23 of 41, 44 false |
| **2026, day 1** (method fixed first) | **14 of 14** caught, 38 of 53 false. Old EFI rule: 14 of 14, 21 of 36 false. One wet spell in a drought year |
| All six seasons, day 1 | 151 of 249 caught, 270 of 421 false. Day 2: 144 of 249, 315 of 474 false |
| How often it comes true, day 1 (2021–26) | Yellow about 3 in 10, orange about 1 in 2; very heavy rain after orange only about 1 in 7 |
| District warnings, day 1 | 2021–24: 20 of 37 came true. 2025: 7 of 8 |
| Runtime | September ≈ 20 s, June–July (67 runs) ≈ 40 s on a laptop, four cores |

## Do not say

- That it is operational, or that IMD uses it. It is a prototype in shadow mode.
- "118 of 194" without the false warnings (190), or without 2025 (19 of 41, no better than the old rule, and 0 of 7 in June–July).
- That 41 % of day-2 warnings come true. That was 2021–24 only; over six seasons it is 34 %, and 23 % in 2025–26.
- "We caught every event in 2026" without the 38 false warnings, or without saying it was one wet spell and the old rule did better.
- That forecast rain is proven better than the EFI. The 2026 test reopened that question.
- That the tool proposes red, or that orange means very heavy rain is likely. Neither is true.
- That the EFI sets the warnings. It did until 31 Dec 2026; now it only shows how unusual the forecast is.
- That the NCMRWF replay is done. It is not run yet; every result here is from NOAA GEFS.
- That the cut-offs are final. They were tested with each year held out, but on one district and one model.
- That we warned Loha before its 201 mm. GEFS forecast 30 mm there and it stayed green; only 3 nearby talukas were coloured.
- That live mode gives a full day-1 warning. Runs appear at about 12:15 IST, 7 hours into day 1; the first full day is day 2 (111 of 194 caught, 163 of 276 false).
- That live mode has been tested on real monsoon days. It was built in the dry season; only the replays cover rain.
- That IMD's date stamp is confirmed. Every season points to the day the 24 h ends, but IMD has not confirmed it, so matches use ±1 day.
- That the EFI gives fewer false warnings because it knows the season. 2021–24 showed the opposite.
- That district warnings almost always come true. 7 of 8 did in 2025, but only 20 of 37 in 2021–24.

## Credits to show (end card or description)

Forecasts: NOAA GEFS via dynamical.org (CC BY 4.0). Observations: India Meteorological Department real-time
gridded rainfall (provisional). Taluka boundaries © OpenStreetMap contributors (ODbL). EFI method: ECMWF
(Lalaurette 2003).

The Marathi reason text has not yet been reviewed by a native speaker; have someone read it before
recording if you will show it on screen for long.
