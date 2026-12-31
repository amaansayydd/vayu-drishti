"""VAYU-DRISHTI forecaster review dashboard (Streamlit).

    uv run streamlit run dashboard/app.py

Default view: the August 2025 replay for Nanded (NOAA GEFS), with IMD's observed rain beside it. Forecast rain
sets the colours (cut-offs learned on 2021-24, docs/rain_colour_rule.md); the EFI is shown beside it. Needs `vayu replay --event monsoon_2025_aug` (and `monsoon_2025_sep_gefs`) and `vayu obs-rain`.
"Live forecast" fetches the newest GEFS run (vayu/live.py, docs/live_mode.md) and has no EFI and no observations yet.
A SYNTHETIC mode remains for testing the interface without data, with a banner saying so.

Flow: pick a model run and forecast day -> forecast rain and EFI maps, proposed taluka colours, IMD observed rain
-> forecaster approves/rejects each proposal -> CAP 1.2 (status=Test) download.
"""

from __future__ import annotations

import datetime as dt
import io
import sys
import zipfile
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
import xarray as xr
from matplotlib.colors import BoundaryNorm, ListedColormap

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vayu.alert.cap import build_alert  # noqa: E402
from vayu.alert.reasons import Proposal  # noqa: E402
from vayu.config import data_path, load_config  # noqa: E402

IMD_RGB = {"green": "#2e7d32", "yellow": "#fbc02d", "orange": "#ef6c00", "red": "#c62828"}
LIVE = "Live forecast (newest GEFS run)"
COLOUR_ORDER = {"red": 0, "orange": 1, "yellow": 2, "green": 3}
# Replays shown in the sidebar: event name -> (label, default model run).
EVENTS = {"monsoon_2025_aug": ("August 2025 replay (NOAA GEFS)", "2025-08-14"),
          "monsoon_2025_sep_gefs": ("September 2025 test (NOAA GEFS)", "2025-09-26"),
          "monsoon_2025_junjul_gefs": ("June–July 2025 test (NOAA GEFS)", "2025-06-26")}
RAIN_LEVELS = [0, 2.5, 15.6, 35.6, 64.5, 115.6, 204.5, 400]          # IMD rain categories (mm/24 h)
FC_LEVELS = [0, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 120]          # GEFS is too dry, so its map needs a finer scale
FC_CMAP = plt.get_cmap("YlGnBu", len(FC_LEVELS) - 1)
RAIN_CMAP = ListedColormap(["#f7f7f7", "#c6dbef", "#6baed6", "#2171b5", "#fdae61", "#d7301f", "#67000d"])
T = {
    "English": {"run": "Model run (00 UTC)", "day": "Forecast day",
                "none": "No warning proposed for any taluka on this day.", "props": "Proposals for forecaster review",
                "live": "Next 10 days: forecast rain per taluka (mm)", "taluka": "Taluka", "approve": "Approve", "reject": "Reject", "approved": "✅ approved", "rejected": "❌ rejected",
                "pending": "⏳ pending"},
    "मराठी": {"run": "मॉडेल रन (00 UTC)", "day": "अंदाजाचा दिवस",
              "none": "या दिवशी कोणत्याही तालुक्यासाठी इशारा प्रस्तावित नाही.", "props": "पूर्वानुमानकारांच्या पुनरावलोकनासाठी प्रस्ताव",
              "live": "पुढील 10 दिवस: प्रत्येक तालुक्यातील पावसाचा अंदाज (मिमी)", "taluka": "तालुका", "approve": "मंजूर करा", "reject": "नाकारा", "approved": "✅ मंजूर", "rejected": "❌ नाकारले",
              "pending": "⏳ प्रलंबित"},
}
# Map text stays in English: matplotlib has no Devanagari shaping (vowel signs and conjuncts would render
# wrongly), so Marathi appears only in the page text, which the browser shapes correctly.
MAP_TITLES = {"rain": "GEFS forecast rain (sets the colours)", "efi": "EFI · how unusual for the season", "prop": "Proposed colour per taluka",
              "obs": "IMD observed rain (provisional)"}

st.set_page_config(page_title="VAYU-DRISHTI", page_icon="🌧️", layout="wide")
cfg = load_config()
YELLOW_MM = cfg["colour_rules"]["rain_mean"]["yellow"]["min_mm"]
ORANGE_MM = cfg["colour_rules"]["rain_mean"]["orange"]["min_mm"]
DEMO = Path(__file__).resolve().parent / "demo_data"          # written by build_demo_data.py, for hosting
use_demo = not any((data_path(cfg, "outputs") / "replay" / "gefs" / e / "talukas.csv").exists() for e in EVENTS)
if use_demo:
    replay_dirs = {e: DEMO / "replay" / e for e in EVENTS}
    imd_csvs = sorted((DEMO / "obs").glob("imd_rain_talukas*.csv"))
    imd_ncs = sorted((DEMO / "obs").glob("imd_rain_realtime*.nc"))
    boundaries_path = DEMO / "boundaries" / "nanded_talukas_osm.gpkg"
    hindcast_dir = DEMO
else:
    replay_dirs = {e: data_path(cfg, "outputs") / "replay" / "gefs" / e for e in EVENTS}
    imd_csvs = sorted(data_path(cfg, "obs").glob("imd_rain_talukas_2025-*.csv"))
    imd_ncs = sorted(data_path(cfg, "obs").glob("imd_rain_realtime_2025-*.nc"))
    boundaries_path = data_path(cfg, "boundaries")
    hindcast_dir = data_path(cfg, "outputs") / "hindcast"
available = [e for e in EVENTS if (replay_dirs[e] / "talukas.csv").exists()] if boundaries_path.exists() else []


def _stamp(path: Path) -> float:
    """File modification time: passed to the cached loaders so a refreshed data file is never served stale
    (on Streamlit Cloud a push can update files without restarting the process that holds the cache)."""
    return path.stat().st_mtime if path.exists() else 0.0


@st.cache_data
def load_replay(path: Path, stamp: float) -> pd.DataFrame:
    return pd.read_csv(path)


@st.cache_data
def load_imd(path: Path | None, stamp: float) -> pd.DataFrame | None:
    return pd.read_csv(path) if path else None


@st.cache_resource
def load_talukas():
    from vayu.boundaries import load

    return load(boundaries_path)


@st.cache_resource
def load_imd_grid(path: Path | None, stamp: float):
    return xr.open_dataset(path)["rain"].load() if path else None


@st.cache_resource
def load_fields(path: Path, stamp: float) -> xr.Dataset:
    return xr.open_dataset(path).load()


@st.cache_data(ttl=1800, show_spinner="Fetching the newest GEFS run (15 to 30 seconds)…")
def fetch_live():
    """Newest complete run, shared by all visitors and refreshed after 30 minutes. A failure is not cached."""
    from vayu import live

    fields, rows = live.fetch(cfg, load_talukas())
    if not use_demo:                    # on a laptop, keep the run: for scoring later, and for a venue without internet
        live.save(fields, rows, data_path(cfg, "outputs"))
    return fields, rows


def nanded_crop(da: xr.DataArray) -> xr.DataArray:
    b = cfg["area"]["nanded"]
    return da.sel(latitude=slice(b["south"], b["north"]), longitude=slice(b["west"], b["east"]))


def style_axes(ax, talukas, title):
    talukas.boundary.plot(ax=ax, color="k", linewidth=0.5)
    b = talukas.total_bounds
    ax.set_xlim(b[0] - 0.05, b[2] + 0.05); ax.set_ylim(b[1] - 0.05, b[3] + 0.05)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel("")
    ax.set_title(title, fontsize=10)


def label_talukas(ax, talukas):
    for _, t in talukas.iterrows():
        pt = t.geometry.representative_point()
        ax.annotate(t["name"], (pt.x, pt.y), ha="center", va="center", fontsize=6.5)


def cap_zip(rows: list[pd.Series], reviewer: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for r in rows:
            prop = Proposal(**{k: (None if (isinstance(r[k], float) and np.isnan(r[k])) else r[k])
                               for k in Proposal.__dataclass_fields__})
            prop.members_hit, prop.members_total, prop.lead_day = int(prop.members_hit), int(prop.members_total), int(prop.lead_day)
            xml = build_alert(prop, cfg["cap"]["sender"], dt.datetime.now(ZoneInfo("Asia/Kolkata")),
                              status=cfg["cap"]["status"], languages=tuple(cfg["cap"]["languages"]),
                              approved_by=reviewer or None)
            z.writestr(f"vayu_{r['valid_date']}_{r['unit']}_cap12.xml", xml)
    return buf.getvalue()


# ---------------- sidebar ----------------
st.sidebar.markdown("### VAYU-DRISHTI")
lang = st.sidebar.radio("Language / भाषा", ["English", "मराठी"], horizontal=True)
modes = ([LIVE] if boundaries_path.exists() else []) + [EVENTS[e][0] for e in available] + ["Synthetic demo"]
mode = st.sidebar.radio("Data", modes, index=1 if available else 0)      # opens on August 2025, not on the live run
is_live = mode == LIVE
event = next((e for e in available if EVENTS[e][0] == mode), None)
tx = T[lang]
mr = lang == "मराठी"

st.title("VAYU-DRISHTI · वायु-दृष्टी")
st.caption("Extreme-rain early warning for Nanded district: ensemble rain forecast → "
           "taluka colour proposals with reasons → forecaster approval → CAP alert. Shadow mode: alerts are status=Test.")

if mode.startswith("Synthetic"):
    from vayu.demo import synthetic_case

    st.warning("SYNTHETIC DATA: made-up forecast for testing the interface. Not a result.")
    lead = st.sidebar.slider(tx["day"], 1, 10, 3)
    case = synthetic_case(cfg, lead_day=lead)
    rows = pd.DataFrame(case["rows"])
    fig, ax = plt.subplots(figsize=(6, 4))
    im = ax.pcolormesh(case["lon"], case["lat"], case["efi"], cmap="RdBu_r", vmin=-1, vmax=1, shading="auto")
    fig.colorbar(im, ax=ax); ax.set_title(f"EFI (synthetic), day {lead}")
    st.pyplot(fig)
    st.dataframe(rows.drop(columns=["reason_en", "reason_mr"]), use_container_width=True)
    st.stop()

talukas = load_talukas()
if is_live:
    from vayu.live import IST, day_window, first_full_day, load_saved

    try:
        live_fields, replay = fetch_live()
    except Exception as err:  # noqa: BLE001 - no internet, the store is down, or no complete run
        saved = None if use_demo else load_saved(data_path(cfg, "outputs"))
        if saved is None:
            st.error(f"The live forecast could not be fetched ({type(err).__name__}). Try again in a few minutes, or choose a "
                     "replay in the sidebar.")
            st.stop()
        live_fields, replay = saved
        st.warning("No connection to the forecast source: showing the last run saved on this computer.")
    imd = None
    init = live_fields.attrs["init_date"]
    init_day, now = dt.date.fromisoformat(init), dt.datetime.now(IST)
    lead = st.sidebar.slider(tx["day"], 1, int(replay["lead_day"].max()), first_full_day(init_day, now), key=f"live_day_{init}")
    start, end = day_window(init_day, lead)
    st.sidebar.caption(f"Day {lead}: {start:%d %b %H:%M} to {end:%d %b %H:%M} IST. "
                       + ("Already over." if end <= now else "Already under way." if start <= now else ""))
    if st.sidebar.button("Check for a newer run"):
        fetch_live.clear(); st.rerun()
    fields = live_fields.sel(lead_day=lead)
else:
    out_dir = replay_dirs[event]
    replay = load_replay(out_dir / "talukas.csv", _stamp(out_dir / "talukas.csv"))
    imd_csv = imd_csvs[-1] if imd_csvs else None
    imd = load_imd(imd_csv, _stamp(imd_csv) if imd_csv else 0.0)
    inits = sorted(replay["init_date"].unique())
    init = st.sidebar.select_slider(tx["run"], options=inits,
                                    value=EVENTS[event][1] if EVENTS[event][1] in inits else inits[0])
    lead = st.sidebar.slider(tx["day"], 1, int(replay["lead_day"].max()), 1)
    fields = load_fields(out_dir / f"{init}.nc", _stamp(out_dir / f"{init}.nc")).sel(lead_day=lead)
st.sidebar.caption("Forecast day 1 = first 24 h after the 00 UTC run (05:30 IST to 05:30 IST next morning).")

day_rows = replay[(replay["init_date"] == init) & (replay["lead_day"] == lead)].copy()
rain_day = day_rows["valid_date"].iloc[0]

if is_live:
    tab_review, tab_how = st.tabs(["Live forecast and review", "How it works"])
else:
    tab_review, tab_event, tab_verify, tab_how = st.tabs(
        ["Forecaster review", "Event timeline", "Verification vs IMD", "How it works"])

# ---------------- review ----------------
with tab_review:
    if is_live:
        st.error("**Not an official warning.** This is a student prototype in shadow mode. For real decisions follow IMD "
                 "(mausam.imd.gov.in) and the district administration.")
        age_h = (now - day_window(init_day, 1)[0]).total_seconds() / 3600
        if age_h > 36:
            st.warning(f"This run is {age_h:.0f} hours old. A newer one should exist: the source may be late.")
        if init_day.month not in cfg["colour_rules"]["rain_mean"]["learned_months"]:
            st.info("**Outside the monsoon.** The colour cut-offs were learned on June–September rain and are untested at this "
                    "time of year, so no success rate is given. Nanded is normally dry now: all green is what to expect.")
    c = st.columns(4)
    c[0].metric("Rain day", pd.Timestamp(rain_day).strftime("%d %b"))
    c[1].metric("Issued from run", pd.Timestamp(init).strftime("%d %b"), f"day {lead}", delta_color="off")
    if is_live:
        c[2].metric("Forecasts averaged", int(live_fields.attrs["members"]), "of 31 GEFS members", delta_color="off")
    else:
        c[2].metric("Model-climate sample", f"{int(day_rows['clim_samples'].iloc[0]):,}", "past GEFS forecasts / cell", delta_color="off")
    c[3].metric("Non-green proposals", int((day_rows["colour"] != "green").sum()), "of 16 talukas", delta_color="off")

    from vayu.alert.district import district_summary

    summ = district_summary(day_rows.to_dict("records"), "Nanded", "नांदेड")
    box = {"green": st.info, "yellow": st.warning, "orange": st.warning, "red": st.error}[summ["colour"]]
    box(("**जिल्हा सारांश:** " + summ["text_mr"]) if mr else ("**District summary:** " + summ["text_en"]))

    if is_live:
        st.markdown(f"**{tx['live']}**")
        names = replay.drop_duplicates("unit").set_index("unit")["unit_mr"]
        head = lambda d: pd.Timestamp(d).strftime("%d %b")  # noqa: E731
        mm, colr = (replay.pivot(index="unit", columns="valid_date", values=v).rename(columns=head) for v in ("ens_mean_mm", "colour"))
        if mr:
            mm.index = colr.index = [names[u] for u in mm.index]
        mm.index.name = colr.index.name = tx["taluka"]
        # Green cells stay plain so that a warning stands out.
        shade = colr.map(lambda v: "" if v == "green" else f"background-color: {IMD_RGB[v]}aa; font-weight: 600")
        st.dataframe(mm.style.format("{:.0f}").apply(lambda _: shade, axis=None), use_container_width=True, height=600)
        st.caption("Average of the GEFS forecasts for the 24 h starting 05:30 IST on each date. Coloured cells have a warning "
                   "proposal; no colour means green. Maps and proposals below are for the forecast day chosen in the sidebar.")
        fig, axes = plt.subplots(1, 2, figsize=(13, 5.6))
    else:
        imd_shift = st.radio("IMD date shown", [0, 1], horizontal=True,
                             format_func=lambda k: "same date as rain day" if k == 0 else "next date (IMD's 24 h ends 08:30 IST next morning)")
        obs_date = (pd.Timestamp(rain_day) + pd.Timedelta(days=imd_shift)).strftime("%Y-%m-%d")
        fig, grid_axes = plt.subplots(2, 2, figsize=(13, 11))
        axes = grid_axes.ravel()
    g = nanded_crop(fields["ens_mean"])
    im = axes[0].pcolormesh(g.longitude, g.latitude, g, cmap=FC_CMAP, norm=BoundaryNorm(FC_LEVELS, FC_CMAP.N), shading="nearest")
    fig.colorbar(im, ax=axes[0], fraction=0.046, pad=0.02, label="mm / 24 h, average of 31 forecasts", ticks=FC_LEVELS)
    style_axes(axes[0], talukas, MAP_TITLES["rain"])

    cols = [IMD_RGB[day_rows.set_index("unit").loc[n, "colour"]] for n in talukas["name"]]
    talukas.plot(ax=axes[1], color=cols, edgecolor="white", linewidth=0.8)
    label_talukas(axes[1], talukas)
    style_axes(axes[1], talukas, MAP_TITLES["prop"])

    if not is_live:
        e = nanded_crop(fields["efi"])
        im = axes[2].pcolormesh(e.longitude, e.latitude, e, cmap="RdBu_r", vmin=-1, vmax=1, shading="nearest")
        fig.colorbar(im, ax=axes[2], fraction=0.046, pad=0.02, label="EFI")
        style_axes(axes[2], talukas, MAP_TITLES["efi"])

        grid = load_imd_grid(imd_ncs[-1] if imd_ncs else None, _stamp(imd_ncs[-1]) if imd_ncs else 0.0)
        if grid is not None and np.datetime64(obs_date) in grid["time"].values:
            o = nanded_crop(grid.sel(time=obs_date))
            im = axes[3].pcolormesh(o.longitude, o.latitude, o, cmap=RAIN_CMAP,
                                    norm=BoundaryNorm(RAIN_LEVELS, RAIN_CMAP.N), shading="nearest")
            fig.colorbar(im, ax=axes[3], fraction=0.046, pad=0.02, label="mm / 24 h", ticks=RAIN_LEVELS[:-1])
        label_talukas(axes[3], talukas)
        style_axes(axes[3], talukas, f"{MAP_TITLES['obs']}, IMD date {pd.Timestamp(obs_date):%d %b}")
    fig.tight_layout()
    st.pyplot(fig)
    d = min(lead, len(YELLOW_MM)) - 1
    st.caption(f"**Colours, forecast day {lead}:** yellow from {YELLOW_MM[d]} mm of forecast rain averaged over the taluka"
               + (f", orange from {ORANGE_MM[lead - 1]} mm" if lead <= len(ORANGE_MM) else "; no orange after day 3, and most "
                  "warnings this far ahead are false")
               + ". The cut-offs are far below IMD's 64.5 mm because GEFS forecasts too little rain; they were learned on the "
                 "2021–24 monsoons. " + ("" if is_live else "The two rain maps use different scales. ")
               + "Red is not proposed: there was no case to learn it from.")
    st.caption("New runs appear at about 12:15 IST, when day 1 is already 7 hours old, so the page opens on the next full day. "
               "The EFI and IMD's observed rain are not shown live. Forecast: NOAA GEFS via dynamical.org (CC BY 4.0). "
               "Boundaries © OpenStreetMap contributors (ODbL)." if is_live else
               "EFI: +1 = every member beyond anything GEFS forecast for this lead day within ±15 days of this date in "
               "2021–24; 0 = a normal forecast. IMD panel: 24 h ending 08:30 IST; IMD's date stamp is "
               "unverified (±1 day). Forecast: NOAA GEFS via dynamical.org (CC BY 4.0). Observations: IMD "
               "real-time gridded rainfall (provisional). Boundaries © OpenStreetMap contributors (ODbL).")

    left, right = (None, st.container()) if is_live else st.columns([3, 2])      # live has no IMD table to put on the left
    if left is not None and imd is not None:
        with left:
            obs_day = imd[imd["date"] == rain_day].set_index("taluka")
            nxt = (pd.Timestamp(rain_day) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            obs_next = imd[imd["date"] == nxt].set_index("taluka")
            tbl = day_rows.set_index("unit")[["colour", "ens_mean_mm", "efi", "colour_efi"]].copy()
            tbl["IMD same date (mm)"] = obs_day["mean_mm"]
            tbl["IMD next date (mm)"] = obs_next["mean_mm"]
            tbl = tbl.rename(columns={"ens_mean_mm": "GEFS rain (mm)", "efi": "EFI (max)", "colour_efi": "old EFI rule"})
            tbl = tbl.sort_values("GEFS rain (mm)", ascending=False)
            st.dataframe(tbl.style.format(precision=2).apply(
                lambda s: [f"background-color: {IMD_RGB[v]}55" for v in s], subset=["colour", "old EFI rule"]),
                use_container_width=True, height=300)

    with right:
        st.subheader(tx["props"])
        cap_box = st.container()      # filled after the cards, shown above them
        if "decisions" not in st.session_state:
            st.session_state.decisions = {}
        props = day_rows[day_rows["colour"] != "green"].sort_values("colour", key=lambda s: s.map(COLOUR_ORDER))
        if props.empty:
            st.info(tx["none"])
        reason_col = "reason_mr" if mr else "reason_en"
        for i, r in props.iterrows():
            key = f"{r['init_date']}|{r['lead_day']}|{r['unit']}"
            decision = st.session_state.decisions.get(key, "pending")
            with st.container(border=True):
                name = r["unit_mr"] if (mr and isinstance(r["unit_mr"], str)) else r["unit"]
                badge = tx.get(decision, tx["pending"])
                st.markdown(f"<span style='background:{IMD_RGB[r['colour']]};color:white;padding:2px 8px;"
                            f"border-radius:4px'>{r['colour'].upper()}</span> &nbsp; **{name}** &nbsp; {badge}",
                            unsafe_allow_html=True)
                st.caption(r[reason_col])
                b1, b2 = st.columns(2)
                if b1.button(tx["approve"], key=f"a{key}", use_container_width=True):
                    st.session_state.decisions[key] = "approved"; st.rerun()
                if b2.button(tx["reject"], key=f"r{key}", use_container_width=True):
                    st.session_state.decisions[key] = "rejected"; st.rerun()

        approved = [r for _, r in props.iterrows()
                    if st.session_state.decisions.get(f"{r['init_date']}|{r['lead_day']}|{r['unit']}") == "approved"]
        if approved:
            with cap_box:
                reviewer = st.text_input("Reviewing forecaster", value="")
                st.download_button(f"Download {len(approved)} approved alert(s) · CAP 1.2, English + Marathi, status=Test",
                                   cap_zip(approved, reviewer), file_name=f"vayu_alerts_{rain_day}.zip",
                                   mime="application/zip", type="primary", use_container_width=True)
                with st.expander("Preview CAP XML"):
                    z = zipfile.ZipFile(io.BytesIO(cap_zip(approved[:1], reviewer)))
                    from xml.dom import minidom

                    pretty = minidom.parseString(z.read(z.namelist()[0])).toprettyxml(indent="  ")
                    st.code("\n".join(l for l in pretty.splitlines() if l.strip()), language="xml")

# ---------------- how it works ----------------
with tab_how:
    st.markdown("""
**1 · Ensemble forecast.** NOAA GEFS, 31 members, 0.25°, 10 days. (NCMRWF's finer 12 km ensemble is planned.)
Each run is turned into daily rain per member.

**2 · Forecast rain sets the colour.** GEFS forecasts too little rain at 25 km, so IMD's 64.5 mm would almost never be reached. The
2021–24 monsoons show which *forecast* amounts were followed by real heavy rain: from 32 mm one day ahead, 25 mm two days ahead and
23 mm three days ahead. Those are the yellow cut-offs; orange marks the heaviest forecasts (44, 33 and 29 mm).

**3 · How unusual is it?** The **Extreme Forecast Index** (EFI, ECMWF's method) compares each forecast with 3,844 past GEFS
forecasts for the same lead day and season (±15 days, 2021–2024; 2025 held out). It used to set the colours. On 2021–24, plain
forecast rain did better, so the EFI is now context: it tells the forecaster whether this much rain is unusual for the season.
In 2026 the EFI rule did better, so which of the two should set the colours is being decided again.
Each of Nanded's 16 talukas (OpenStreetMap boundaries) gets a proposed colour with a plain reason in English and Marathi, including how
often proposals like it came true.

**4 · Forecaster decides.** Nothing goes out automatically. The forecaster approves or rejects each proposal;
approved ones are exported as CAP 1.2 alerts (the format used by India's Sachet / NDMA common alerting
system), marked status=Test while in shadow mode.

**Live or replay.** "Live forecast" runs steps 1, 2 and 4 on the newest GEFS run, published daily at about 12:15 IST. The replays do
the same for 2025 dates, so they can be checked against what really fell.

**5 · Verify.** Every replayed proposal is scored against IMD's observed gridded rainfall.

Runs on a student laptop: a month's replay (25 runs × 10 days × 16 talukas) takes about 20 seconds on four cores.
""")

if is_live:           # nothing observed yet, so no timeline or scores
    st.stop()

# ---------------- event timeline ----------------
with tab_event:
    st.markdown("**Did the forecast see it coming?** Top: IMD's observed rain (bars) and the wettest taluka in GEFS's average "
                "forecast for that day, issued 1, 3 and 5 days ahead (lines). Bottom: how unusual that was (EFI).")
    LEADS = ((1, "#c62828"), (3, "#ef6c00"), (5, "#7b1fa2"))

    def timeline(bars: list[tuple[pd.Series, str, str]], rows: pd.DataFrame, days: list[str], leads):
        """IMD bars with GEFS rain lines on the same mm axis, EFI below. `rows` holds one or more talukas."""
        fig, (ax, ax2) = plt.subplots(2, 1, figsize=(12, 6), sharex=True, height_ratios=[3, 1.3])
        x = pd.to_datetime(days)
        for v, colr, label in bars:
            ax.bar(x, v, color=colr, label=label)
        for ld, colr in leads:
            top = rows[rows["lead_day"] == ld].groupby("valid_date")[["ens_mean_mm", "efi"]].max().reindex(days)
            ax.plot(x, top["ens_mean_mm"], marker="o", ms=3, color=colr, label=f"GEFS forecast, day {ld}")
            ax2.plot(x, top["efi"], marker="o", ms=3, color=colr)
        ax.axhline(YELLOW_MM[0], color="#b8860b", lw=0.9, ls="--")
        ax.axhline(64.5, color="#2171b5", lw=0.8, ls=":")
        ax.text(x[0], 66.5, "heavy rain (IMD) 64.5 mm", fontsize=8, color="#2171b5")
        ax.text(x[-1], YELLOW_MM[0] + 2, f"yellow from {YELLOW_MM[0]} mm of GEFS rain (day 1)", fontsize=8, ha="right", color="#8a6508")
        ax.set_ylabel("mm / 24 h"); ax.legend(loc="upper left", fontsize=8, ncol=2)
        ax2.axhline(0, color="grey", lw=0.6); ax2.set_ylim(-1, 1); ax2.set_ylabel("EFI")
        fig.autofmt_xdate(); fig.tight_layout()
        st.pyplot(fig)

    if imd is not None:
        days = sorted(replay["valid_date"].unique())
        obs = imd[imd["date"].isin(days)].groupby("date")["mean_mm"].agg(["mean", "max"]).reindex(days)
        timeline([(obs["max"], "#c6dbef", "IMD wettest taluka"), (obs["mean"], "#2171b5", "IMD district mean")], replay, days, LEADS)
        st.caption("GEFS lines sit far below IMD's bars because the model is too dry; that is why the yellow line is at "
                   f"{YELLOW_MM[0]} mm. IMD seems to stamp each 24 h with the day it ends (not confirmed by IMD), so a peak "
                   "usually sits one day after the forecast's rain day.")

        pick = st.selectbox("Taluka", talukas["name"].tolist(), index=talukas["name"].tolist().index("Loha"))
        t_obs = imd[(imd["taluka"] == pick) & imd["date"].isin(days)].set_index("date")["mean_mm"].reindex(days)
        timeline([(t_obs, "#2171b5", f"IMD {pick}")], replay[replay["unit"] == pick], days, LEADS[:2])

# ---------------- verification ----------------
LIMITS = {
    "monsoon_2025_aug": "Honest limits: one month, one district, one model. About half the day-1 taluka warnings were false. The "
                        "late-August downpour (201 mm in Loha) was seen only one day ahead and only for 3 of the 14 talukas "
                        "that got heavy rain; Loha itself stayed green. The old EFI rule caught slightly more here (19 against "
                        "16), but its cut-offs were chosen on this same month. IMD data is provisional.",
    "monsoon_2025_sep_gefs": "3 of the 4 heavy-rain taluka-days (Kandhar, Loha, Nanded on 27 Sep) were caught, from up to 7 days "
                             "ahead; Mahur's 81 mm on 11 Sep was missed. Too much area is warned: on 26 Sep, 11 talukas were "
                             "yellow and 3 got heavy rain. Two to four days ahead, about 9 in 10 warnings were false. "
                             "Only 4 heavy-rain taluka-days, so the scores are noisy. IMD data is provisional.",
    "monsoon_2025_junjul_gefs": "Weak result: one day ahead, none of the 7 heavy-rain taluka-days was caught and all 18 warnings "
                                "were false (14 of them on 25 July; the heavy rain has IMD's date 27 July, just outside the ±1 day window). Two days ahead it caught 4 of 7, with 30 "
                                "false. The old EFI rule caught 1 of 7 with 1 false warning. IMD data is provisional.",
}


@st.cache_data
def season_table(stamps: tuple[tuple[str, float], ...], imd: pd.DataFrame) -> pd.DataFrame:
    """Day-1 scores for every replay on disk, so a strong month is never shown without the weak ones."""
    from vayu.replay import verify, verify_district

    out = []
    for e, _ in stamps:
        rep = pd.read_csv(replay_dirs[e] / "talukas.csv")
        rep = rep[rep["lead_day"] == 1]
        v, o, d = verify(rep, imd).iloc[0], verify(rep, imd, flag="colour_efi").iloc[0], verify_district(rep, imd).iloc[0]
        out.append({"Replay": EVENTS[e][0].split(" (")[0], "Heavy-rain taluka-days": int(v["heavy_taluka_days"]),
                    "Caught · forecast rain": int(v["detected"]), "Caught · old EFI rule": int(o["detected"]),
                    "False · forecast rain": int(v["flags"] - v["flags_near_heavy_rain"]),
                    "False · old EFI rule": int(o["flags"] - o["flags_near_heavy_rain"]),
                    "District-days warned": int(d["district_days_warned"]), "Came true": int(d["hits"]),
                    "District-days missed": int(d["misses"])})
    df = pd.DataFrame(out)
    return pd.concat([df, pd.DataFrame([{"Replay": "All 2025", **df.drop(columns="Replay").sum().to_dict()}])], ignore_index=True)


with tab_verify:
    from vayu.replay import verify

    rule_csv, efi_csv = hindcast_dir / "rain_rule_2021_24.csv", hindcast_dir / "hindcast_2021_24.csv"
    record_csv = hindcast_dir / "track_record_2021_26.csv"
    if record_csv.exists():
        rec = pd.read_csv(record_csv)
        rec["Season"], rec["d"] = rec["season"], rec["lead_day"]
        both = rec[rec["d"] <= 2].groupby(["d", "rule", "Season"])[["heavy", "caught", "warnings", "false"]].sum()
        st.markdown("**All six monsoons, both rules.** \"Heavy\" counts taluka-days where IMD shows 64.5 mm or more. 2026 was "
                    "the fairest test: the method was published before any 2026 data was downloaded.")
        for d in (1, 2):
            one = both.loc[d]
            rows = []
            for s in [*rec["Season"].unique(), "All six"]:
                r = one.xs(s, level="Season") if s != "All six" else one.groupby("rule").sum()
                a, b = r.loc["forecast rain"], r.loc["EFI (old rule)"]
                rows.append({"Season": s, "Heavy": int(a["heavy"]), "Caught · forecast rain": int(a["caught"]),
                             "Caught · EFI": int(b["caught"]), "False · forecast rain": f"{int(a['false'])} of {int(a['warnings'])}",
                             "False · EFI": f"{int(b['false'])} of {int(b['warnings'])}"})
            st.markdown(f"Forecast day {d}" + (" (the first full day a live warning can cover)" if d == 2 else ""))
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        st.warning("**The choice of rule is open again.** In 2026 the old EFI rule did better one and two days ahead: one day ahead both "
                   "caught all 14 heavy-rain taluka-days, but forecast rain gave 38 false warnings against 21. All 14 came from "
                   "one wet spell (29–31 July) in a drought year, so this does not settle it either way. Forecast rain keeps "
                   "setting the colours until both rules are tested again on more seasons, before June 2027. The success rates "
                   "quoted with each proposal were lowered to the six-season figures.")
    if rule_csv.exists() and efi_csv.exists():
        st.markdown("**The seasons the cut-offs were learned on: monsoons 2021–24, forecast day 1.** 488 runs, 194 heavy-rain "
                    "taluka-days. Each year is scored with what the other three years taught.")
        k = pd.read_csv(rule_csv)
        old = pd.read_csv(efi_csv).query("rule == 'EFI'")[["heavy", "caught", "warnings", "false"]].sum()
        new = k.iloc[0]
        cmp = pd.DataFrame([{"Rule": n, "Heavy-rain taluka-days": int(x["heavy"]), "Caught": int(x["caught"]),
                             "Warnings": int(x["warnings"]), "False": int(x["false"]),
                             "Share false": f"{x['false'] / x['warnings']:.0%}"}
                            for n, x in (("Forecast rain (sets the colours)", new), ("EFI (the old rule)", old))])
        st.dataframe(cmp, hide_index=True, use_container_width=True)
        st.info(f"**Why the colours were switched to forecast rain:** it caught {int(new['caught'])} of {int(new['heavy'])} heavy-rain "
                   f"taluka-days against {int(old['caught'])} for the EFI, with the same number of false warnings "
                   f"({int(new['false'])} and {int(old['false'])}). Most of Nanded's heavy rain falls in July, when heavy rain is "
                   "normal for GEFS, so the EFI marks it down. Still, most warnings are false: a forecaster must check each one.")
        with st.expander("How often each colour came true, by forecast day (2021–24)"):
            pct = lambda v: "–" if pd.isna(v) else f"{v:.0%}"  # noqa: E731
            st.dataframe(pd.DataFrame({
                "Forecast day": k["lead_day"], "Caught of 194": k["caught"], "Warnings": k["warnings"], "False": k["false"],
                "Yellow followed by heavy rain": k["yellow_came_true"].map(pct),
                "Orange followed by heavy rain": k["orange_came_true"].map(pct),
                "Orange followed by very heavy rain": k["orange_very_heavy"].map(pct)}), hide_index=True, use_container_width=True)
            st.caption("Orange means the heaviest forecasts, which come true more often. It does not mean very heavy rain "
                       "(≥ 115.6 mm) is likely: GEFS cannot tell the two apart. Details: docs/rain_colour_rule.md.")

    if imd is not None:
        st.markdown("**All 2025 replays, forecast day 1.** The rain cut-offs come from 2021–24 and were fixed before this was run.")
        st.dataframe(season_table(tuple((e, _stamp(replay_dirs[e] / "talukas.csv")) for e in available), imd),
                     hide_index=True, use_container_width=True)
        st.warning("**On 2025 the switch did not help one day ahead:** forecast rain caught 19 of 41 against 23 for the old EFI rule, "
                   "with about as many false warnings (42 and 44). The EFI's cut-offs were chosen on August 2025, which "
                   "flatters it. Two and "
                   "three days ahead it caught more than the EFI (19 against 13, 12 against 8), with many more false warnings "
                   "(103 against 43, 86 against 22).")
        st.markdown(f"### {EVENTS[event][0]}")
        st.markdown("**Heavy-rain taluka-days** (IMD taluka mean ≥ 64.5 mm) in the replay window, and how many "
                    "the proposals caught. A flag counts as a hit if IMD shows heavy rain in that taluka within ±1 day.")
        v_new, v_efi, v_abs = (verify(replay, imd, flag=f) for f in ("colour", "colour_efi", "absolute"))
        comp = pd.DataFrame({
            "Forecast day": v_new["lead_day"],
            "Heavy-rain taluka-days": v_new["heavy_taluka_days"],
            "Caught": v_new["detected"],
            "Warnings": v_new["flags"],
            "False": v_new["flags"] - v_new["flags_near_heavy_rain"],
            "Caught · old EFI rule": v_efi["detected"],
            "False · old EFI rule": v_efi["flags"] - v_efi["flags_near_heavy_rain"],
            "Caught · IMD's 64.5 mm unadjusted": v_abs["detected"],
        })
        st.dataframe(comp, hide_index=True, use_container_width=True)

        from vayu.replay import verify_district

        vd = verify_district(replay, imd)
        st.markdown("**District level** (how district warnings are judged): a day counts as warned if any taluka "
                    "is coloured, and as a hit if IMD shows heavy rain in any Nanded taluka within ±1 day.")
        st.dataframe(pd.DataFrame({
            "Forecast day": vd["lead_day"], "District-days warned": vd["district_days_warned"],
            "Came true": vd["hits"], "False alarms": vd["false_alarms"], "Missed": vd["misses"],
            "POD": vd["POD"].round(2),
            "FAR": vd["FAR"].round(2).astype(object).where(vd["FAR"].notna(), "–"),
        }), hide_index=True, use_container_width=True)
        st.caption("At 25 km the forecast often sees a district-wide signal but cannot place the patchy downpours. In 2021–24 about "
                   "half of the day-1 district warnings came true (20 of 37) and 64 event days were missed. When most talukas "
                   "are flagged, the district summary says 'heavy rain possible at a few places' instead of implying every "
                   "taluka will get it.")
        st.warning(LIMITS[event])
