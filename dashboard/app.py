"""VAYU-DRISHTI forecaster review dashboard (Streamlit).

    uv run streamlit run dashboard/app.py

Default view: the August 2025 replay for Nanded (NOAA GEFS, EFI against GEFS's own 2021-24 climate),
with IMD's observed rain beside it. September 2025 is the out-of-sample test: same colour rules, chosen on
August. Needs `vayu replay --event monsoon_2025_aug` (and `monsoon_2025_sep_gefs`) and `vayu obs-rain`.
A SYNTHETIC mode remains for testing the interface without data, with a banner saying so.

Flow: pick a model run and forecast day -> EFI map, proposed taluka colours, IMD observed rain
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
COLOUR_ORDER = {"red": 0, "orange": 1, "yellow": 2, "green": 3}
# Replays shown in the sidebar: event name -> (label, default model run). August tuned the EFI colour
# thresholds; September is scored with them unchanged.
EVENTS = {"monsoon_2025_aug": ("August 2025 replay (NOAA GEFS)", "2025-08-14"),
          "monsoon_2025_sep_gefs": ("September 2025 test (NOAA GEFS)", "2025-09-26"),
          "monsoon_2025_junjul_gefs": ("June–July 2025 test (NOAA GEFS)", "2025-06-26")}
TEST_NOTE = {
    "monsoon_2025_sep_gefs": "Out-of-sample test: the EFI colour thresholds (yellow ≥ 0.6, orange ≥ 0.75, red ≥ 0.9) "
                             "were chosen on August 2025 and are applied to September unchanged.",
    "monsoon_2025_junjul_gefs": "Untouched test: the colour rules were frozen before any June or July forecast was "
                                "downloaded, and neither month was used to choose or compare rules.",
}
RAIN_LEVELS = [0, 2.5, 15.6, 35.6, 64.5, 115.6, 204.5, 400]          # IMD rain categories (mm/24 h)
RAIN_CMAP = ListedColormap(["#f7f7f7", "#c6dbef", "#6baed6", "#2171b5", "#fdae61", "#d7301f", "#67000d"])
T = {
    "English": {"run": "Model run (00 UTC)", "day": "Forecast day",
                "none": "No warning proposed for any taluka on this day.", "props": "Proposals for forecaster review",
                "approve": "Approve", "reject": "Reject", "approved": "✅ approved", "rejected": "❌ rejected",
                "pending": "⏳ pending"},
    "मराठी": {"run": "मॉडेल रन (00 UTC)", "day": "अंदाजाचा दिवस",
              "none": "या दिवशी कोणत्याही तालुक्यासाठी इशारा प्रस्तावित नाही.", "props": "पूर्वानुमानकारांच्या पुनरावलोकनासाठी प्रस्ताव",
              "approve": "मंजूर करा", "reject": "नाकारा", "approved": "✅ मंजूर", "rejected": "❌ नाकारले",
              "pending": "⏳ प्रलंबित"},
}
# Map text stays in English: matplotlib has no Devanagari shaping (vowel signs and conjuncts would render
# wrongly), so Marathi appears only in the page text, which the browser shapes correctly.
MAP_TITLES = {"efi": "EFI · how unusual is the forecast rain", "prop": "Proposed colour per taluka",
              "obs": "IMD observed rain (provisional)"}

st.set_page_config(page_title="VAYU-DRISHTI", page_icon="🌧️", layout="wide")
cfg = load_config()
DEMO = Path(__file__).resolve().parent / "demo_data"          # written by build_demo_data.py, for hosting
use_demo = not any((data_path(cfg, "outputs") / "replay" / "gefs" / e / "talukas.csv").exists() for e in EVENTS)
if use_demo:
    replay_dirs = {e: DEMO / "replay" / e for e in EVENTS}
    imd_csvs = sorted((DEMO / "obs").glob("imd_rain_talukas*.csv"))
    imd_ncs = sorted((DEMO / "obs").glob("imd_rain_realtime*.nc"))
    boundaries_path = DEMO / "boundaries" / "nanded_talukas_osm.gpkg"
    hindcast_path = DEMO / "hindcast_2021_24.csv"
else:
    replay_dirs = {e: data_path(cfg, "outputs") / "replay" / "gefs" / e for e in EVENTS}
    imd_csvs = sorted(data_path(cfg, "obs").glob("imd_rain_talukas_*.csv"))
    imd_ncs = sorted(data_path(cfg, "obs").glob("imd_rain_realtime_*.nc"))
    boundaries_path = data_path(cfg, "boundaries")
    hindcast_path = data_path(cfg, "outputs") / "hindcast" / "hindcast_2021_24.csv"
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
modes = [EVENTS[e][0] for e in available] + ["Synthetic demo"]
mode = st.sidebar.radio("Data", modes, index=0)
event = next((e for e in available if EVENTS[e][0] == mode), None)
tx = T[lang]
mr = lang == "मराठी"

st.title("VAYU-DRISHTI · वायु-दृष्टी")
st.caption("Extreme-rain early warning for Nanded district: ensemble forecast → how unusual (EFI) → "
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

out_dir = replay_dirs[event]
replay = load_replay(out_dir / "talukas.csv", _stamp(out_dir / "talukas.csv"))
imd_csv = imd_csvs[-1] if imd_csvs else None
imd = load_imd(imd_csv, _stamp(imd_csv) if imd_csv else 0.0)
talukas = load_talukas()
inits = sorted(replay["init_date"].unique())
init = st.sidebar.select_slider(tx["run"], options=inits,
                                value=EVENTS[event][1] if EVENTS[event][1] in inits else inits[0])
lead = st.sidebar.slider(tx["day"], 1, int(replay["lead_day"].max()), 1)
st.sidebar.caption("Forecast day 1 = first 24 h after the 00 UTC run (05:30 IST to 05:30 IST next morning).")

day_rows = replay[(replay["init_date"] == init) & (replay["lead_day"] == lead)].copy()
rain_day = day_rows["valid_date"].iloc[0]
fields = load_fields(out_dir / f"{init}.nc", _stamp(out_dir / f"{init}.nc")).sel(lead_day=lead)

tab_review, tab_event, tab_verify, tab_how = st.tabs(
    ["Forecaster review", "Event timeline", "Verification vs IMD", "How it works"])

# ---------------- review ----------------
with tab_review:
    n_clim = int(day_rows["clim_samples"].iloc[0])
    c = st.columns(4)
    c[0].metric("Rain day", pd.Timestamp(rain_day).strftime("%d %b"))
    c[1].metric("Issued from run", pd.Timestamp(init).strftime("%d %b"), f"day {lead}", delta_color="off")
    c[2].metric("Model-climate sample", f"{n_clim:,}", "past GEFS forecasts / cell", delta_color="off")
    c[3].metric("Non-green proposals", int((day_rows["colour"] != "green").sum()), "of 16 talukas", delta_color="off")

    from vayu.alert.district import district_summary

    summ = district_summary(day_rows.to_dict("records"), "Nanded", "नांदेड")
    box = {"green": st.info, "yellow": st.warning, "orange": st.warning, "red": st.error}[summ["colour"]]
    box(("**जिल्हा सारांश:** " + summ["text_mr"]) if mr else ("**District summary:** " + summ["text_en"]))

    imd_shift = st.radio("IMD date shown", [0, 1], horizontal=True,
                         format_func=lambda k: "same date as rain day" if k == 0 else "next date (IMD's 24 h ends 08:30 IST next morning)")
    obs_date = (pd.Timestamp(rain_day) + pd.Timedelta(days=imd_shift)).strftime("%Y-%m-%d")
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    e = nanded_crop(fields["efi"])
    im = axes[0].pcolormesh(e.longitude, e.latitude, e, cmap="RdBu_r", vmin=-1, vmax=1, shading="nearest")
    fig.colorbar(im, ax=axes[0], fraction=0.046, pad=0.02, label="EFI")
    style_axes(axes[0], talukas, MAP_TITLES["efi"])

    cols = [IMD_RGB[day_rows.set_index("unit").loc[n, "colour"]] for n in talukas["name"]]
    talukas.plot(ax=axes[1], color=cols, edgecolor="white", linewidth=0.8)
    label_talukas(axes[1], talukas)
    style_axes(axes[1], talukas, MAP_TITLES["prop"])

    grid = load_imd_grid(imd_ncs[-1] if imd_ncs else None, _stamp(imd_ncs[-1]) if imd_ncs else 0.0)
    if grid is not None and np.datetime64(obs_date) in grid["time"].values:
        o = nanded_crop(grid.sel(time=obs_date))
        im = axes[2].pcolormesh(o.longitude, o.latitude, o, cmap=RAIN_CMAP,
                                norm=BoundaryNorm(RAIN_LEVELS, RAIN_CMAP.N), shading="nearest")
        fig.colorbar(im, ax=axes[2], fraction=0.046, pad=0.02, label="mm / 24 h", ticks=RAIN_LEVELS[:-1])
    label_talukas(axes[2], talukas)
    style_axes(axes[2], talukas, f"{MAP_TITLES['obs']}, IMD date {pd.Timestamp(obs_date):%d %b}")
    fig.tight_layout()
    st.pyplot(fig)
    st.caption("EFI: +1 = every member beyond anything GEFS forecast for this lead day within ±15 days of this date in "
               "2021–24; 0 = a normal forecast. IMD panel: 24 h ending 08:30 IST; IMD's date stamp is "
               "unverified (±1 day). Forecast: NOAA GEFS via dynamical.org (CC BY 4.0). Observations: IMD "
               "real-time gridded rainfall (provisional). Boundaries © OpenStreetMap contributors (ODbL).")

    left, right = st.columns([3, 2])
    with left:
        if imd is not None:
            obs_day = imd[imd["date"] == rain_day].set_index("taluka")
            nxt = (pd.Timestamp(rain_day) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            obs_next = imd[imd["date"] == nxt].set_index("taluka")
            tbl = day_rows.set_index("unit")[["colour", "efi", "ens_mean_mm", "p_heavy"]].copy()
            tbl["IMD same date (mm)"] = obs_day["mean_mm"]
            tbl["IMD next date (mm)"] = obs_next["mean_mm"]
            tbl = tbl.rename(columns={"efi": "EFI (max)", "ens_mean_mm": "GEFS mean (mm)", "p_heavy": "P(≥64.5 mm)"})
            tbl = tbl.sort_values("EFI (max)", ascending=False)
            st.dataframe(tbl.style.format(precision=2).apply(
                lambda s: [f"background-color: {IMD_RGB[v]}55" for v in s], subset=["colour"]),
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

# ---------------- event timeline ----------------
with tab_event:
    st.markdown("**Did the EFI see it coming?** IMD observed district rain (bars) against the highest taluka "
                "EFI forecast for that day, issued 1, 3 and 5 days ahead.")
    if imd is not None:
        days = sorted(replay["valid_date"].unique())
        obs = imd[imd["date"].isin(days)].groupby("date")["mean_mm"].agg(["mean", "max"]).reindex(days)
        fig, ax = plt.subplots(figsize=(12, 4))
        x = pd.to_datetime(days)
        ax.bar(x, obs["max"], color="#c6dbef", label="IMD wettest taluka (mm)")
        ax.bar(x, obs["mean"], color="#2171b5", label="IMD district mean (mm)")
        ax.axhline(64.5, color="#2171b5", lw=0.8, ls=":")
        ax.text(x[0], 66, "heavy rain 64.5 mm", fontsize=8, color="#2171b5")
        ax.set_ylabel("IMD rain, mm / 24 h")
        ax2 = ax.twinx()
        for ld, colr in ((1, "#c62828"), (3, "#ef6c00"), (5, "#fbc02d")):
            s = replay[replay["lead_day"] == ld].groupby("valid_date")["efi"].max().reindex(days)
            ax2.plot(x, s, marker="o", ms=3, color=colr, label=f"max taluka EFI, day {ld}")
        ax2.axhline(0.6, color="grey", lw=0.8, ls="--")
        ax2.text(x[-1], 0.62, "yellow ≥ 0.6", fontsize=8, ha="right", color="grey")
        ax2.set_ylim(-0.2, 1.0); ax2.set_ylabel("EFI")
        h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8, ncol=2)
        fig.autofmt_xdate(); fig.tight_layout()
        st.pyplot(fig)
        st.caption("IMD seems to stamp each 24 h with the day it ends (not confirmed by IMD), so a peak usually sits one day after the forecast's rain day.")

        pick = st.selectbox("Taluka", talukas["name"].tolist(), index=talukas["name"].tolist().index("Loha"))
        t_obs = imd[(imd["taluka"] == pick) & imd["date"].isin(days)].set_index("date")["mean_mm"].reindex(days)
        t_fc = replay[(replay["unit"] == pick)].pivot_table(index="valid_date", columns="lead_day", values="efi").reindex(days)
        fig, ax = plt.subplots(figsize=(12, 3))
        ax.bar(x, t_obs, color="#2171b5", label=f"IMD {pick} (mm)")
        ax.set_ylabel("mm")
        ax2 = ax.twinx()
        for ld, colr in ((1, "#c62828"), (3, "#ef6c00")):
            if ld in t_fc:
                ax2.plot(x, t_fc[ld], marker="o", ms=3, color=colr, label=f"EFI day {ld}")
        ax2.set_ylim(-0.4, 1.0)
        h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)
        fig.autofmt_xdate(); fig.tight_layout()
        st.pyplot(fig)

# ---------------- verification ----------------
LIMITS = {
    "monsoon_2025_aug": "Honest limits: one month, one district, one model; colour thresholds were chosen on this "
                        "same month and did much worse on June–July (table at the top); skill fades after "
                        "day 2; the late-August downpour (201 mm in Loha) was flagged only one day ahead. IMD data "
                        "is provisional.",
    "monsoon_2025_sep_gefs": "Out-of-sample result, honestly: 3 of the 4 heavy-rain taluka-days (Kandhar, Loha, "
                             "Nanded on 27 Sep) were flagged 1-4 days ahead; Mahur's 81 mm on 11 Sep was missed. "
                             "Day-1 proposals stayed green on every other day of the month, but for 26-27 Sep the EFI "
                             "coloured all 16 talukas while only 3 got heavy rain (10 of 16 got at least 35.6 mm): "
                             "too much area is warned at taluka level, though the district warning came true (table above). "
                             "Only 4 heavy-rain taluka-days, so the scores are noisy. IMD "
                             "data is provisional.",
    "monsoon_2025_junjul_gefs": "Weak result: 1 of the 7 heavy-rain taluka-days was caught (Mahur, 26 Jun), one day "
                                "ahead; the rest were missed. There were few false warnings (5 taluka warnings in "
                                "67 runs over forecast days 1-3, 4 of them false), but mostly because almost nothing "
                                "was flagged. Lowering the cut-off does not fix it: the EFI barely separated heavy-rain "
                                "days from quiet ones here. The district hit on 22 Jul is generous: Kinwat was flagged, "
                                "Nanded taluka got the rain. IMD data is provisional.",
}


@st.cache_data
def season_table(stamps: tuple[tuple[str, float], ...], imd: pd.DataFrame) -> pd.DataFrame:
    """Day-1 scores for every replay on disk, so a strong month is never shown without the weak ones."""
    from vayu.replay import verify, verify_district

    out = []
    for e, _ in stamps:
        rep = pd.read_csv(replay_dirs[e] / "talukas.csv")
        rep = rep[rep["lead_day"] == 1]
        c = pd.read_csv(replay_dirs[e] / "corrected_mm.csv")
        c = rep.merge(c, on=["init_date", "valid_date", "lead_day", "unit"], how="left", validate="1:1")
        v, a, d = verify(rep, imd).iloc[0], verify(rep, imd, flag="absolute").iloc[0], verify_district(rep, imd).iloc[0]
        c = verify(c, imd, flag=c["warn_corrected_matched"].eq(True)).iloc[0]
        out.append({"Replay": EVENTS[e][0].split(" (")[0], "Heavy-rain taluka-days": int(v["heavy_taluka_days"]),
                    "Caught · EFI": int(v["detected"]), "Caught · corrected mm": int(c["detected"]),
                    "False · EFI": int(v["flags"] - v["flags_near_heavy_rain"]),
                    "False · corrected mm": int(c["flags"] - c["flags_near_heavy_rain"]),
                    "Caught · fixed mm": int(a["detected"]),
                    "District-days warned · EFI": int(d["district_days_warned"]), "Came true": int(d["hits"]),
                    "District-days missed": int(d["misses"])})
    df = pd.DataFrame(out)
    tests = df[[e != "monsoon_2025_aug" for e, _ in stamps]]
    totals = [{"Replay": name, **part.drop(columns="Replay").sum().to_dict()}
              for name, part in (("Tests only (not August)", tests), ("All", df)) if len(part)]
    return pd.concat([df, pd.DataFrame(totals)], ignore_index=True)
with tab_verify:
    from vayu.replay import verify

    if hindcast_path.exists():
        st.markdown("**The largest test: monsoons 2021–24, forecast day 1.** 488 runs, 194 heavy-rain taluka-days. Each year "
                    "is scored using only the other three; cut-offs are the August 2025 ones, unchanged.")
        h = pd.read_csv(hindcast_path)
        h = pd.concat([h, h.groupby("rule", as_index=False)[["heavy", "caught", "warnings", "false"]].sum().assign(year="All")])
        h["year"] = h["year"].astype(str)
        wide = h.pivot(index="year", columns="rule", values=["caught", "false"])
        rules = {"EFI": "EFI", "plain mean rain": "plain mean rain", "corrected mm": "corrected mm"}
        st.dataframe(pd.DataFrame({"Year": wide.index, "Heavy-rain taluka-days": h[h["rule"] == "EFI"].set_index("year")["heavy"]
                                   .reindex(wide.index).to_numpy(),
                                   **{f"Caught · {n}": wide[("caught", r)].to_numpy() for r, n in rules.items()},
                                   **{f"False · {n}": wide[("false", r)].to_numpy() for r, n in rules.items()}}),
                     hide_index=True, use_container_width=True)
        st.warning("**GEFS's plain mean rain did better than the EFI.** It ranks heavy-rain days better (score 0.79 against 0.72, "
                   "where 0.5 is chance; the gap is well outside the noise). Cut to give as many warnings as the EFI, it "
                   "caught 116 of 194 against 77, with 142 false warnings against 190. Why: most of Nanded's heavy rain falls "
                   "in July, when heavy rain is normal for GEFS, so the EFI marks it down. The colours on this dashboard "
                   "still come from the EFI. Details: docs/hindcast_2021_24.md.")

    if imd is not None:
        st.markdown("**All 2025 replays, forecast day 1.** August chose the colour rules, September was used to compare "
                    "rules, and June–July is the only fully untouched test.")
        st.dataframe(season_table(tuple((e, _stamp(replay_dirs[e] / "talukas.csv")
                                         + _stamp(replay_dirs[e] / "corrected_mm.csv")) for e in available), imd),
                     hide_index=True, use_container_width=True)
        st.caption("**Corrected mm** is the fair rival: GEFS rain adjusted for being too dry (46 mm in GEFS stands for "
                   "64.5 mm, learned from IMD's 2021–24 rain) and set to warn about as often as the EFI in August. On the "
                   "two tests both rules caught 4 of 11; the EFI gave fewer false warnings (14 against 44), but nearly all "
                   "of the difference is one wet spell, 22–26 July. Without cut-offs, the EFI is not shown to rank days "
                   "better than the corrected rule, and GEFS's plain mean rain ranks them as well as the EFI. The fixed "
                   "64.5 mm rule is a weak rival: too high for a model this dry. Details: docs/corrected_mm_rule.md.")
        st.markdown(f"### {EVENTS[event][0]}")
        st.markdown("**Heavy-rain taluka-days** (IMD taluka mean ≥ 64.5 mm) in the replay window, and how many "
                    "the proposals caught. A flag counts as a hit if IMD shows heavy rain in that taluka within ±1 day.")
        v_efi = verify(replay, imd, flag="colour")
        v_abs = verify(replay, imd, flag="absolute")
        comp = pd.DataFrame({
            "Forecast day": v_efi["lead_day"],
            "Heavy-rain taluka-days": v_efi["heavy_taluka_days"],
            "Caught · fixed mm threshold": v_abs["detected"],
            "Caught · EFI proposals": v_efi["detected"],
            "POD (EFI)": v_efi["POD"].round(2),
            "Flags raised (EFI)": v_efi["flags"],
            "False-alarm ratio (EFI)": v_efi["FAR"].round(2).astype(object).where(v_efi["FAR"].notna(), "–"),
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
        st.caption("In 2025 taluka-level false alarms were mostly about *where*, not *whether*: at 25 km the forecast "
                   "sees a district-wide signal but cannot place the patchy downpours. That did not hold in 2021–24, "
                   "when only 13 of 36 day-1 district warnings came true. When most talukas "
                   "are flagged, the district summary says 'heavy rain likely at a few places' instead of "
                   "implying every taluka will get it. Rules tried and rejected: see docs/false_alarms.md.")
        d1, a1 = v_efi.iloc[0], v_abs.iloc[0]
        verdict = st.success if d1.detected * 2 >= d1.heavy_taluka_days else st.warning
        verdict(f"Day 1: the fixed IMD threshold rule (≥ half the members ≥ 64.5 mm) caught {int(a1.detected)} of "
                   f"{int(d1.heavy_taluka_days)} heavy-rain taluka-days. Comparing each forecast with GEFS's own "
                   f"climate caught {int(d1.detected)} of {int(d1.heavy_taluka_days)}.")
        if event in TEST_NOTE:
            st.info(TEST_NOTE[event])
        st.warning(LIMITS[event])

# ---------------- how it works ----------------
with tab_how:
    st.markdown("""
**1 · Ensemble forecast.** NOAA GEFS, 31 members, 0.25°, 10 days (NCMRWF NEPS-G for September replays).
Each run is turned into daily rain per member.

**2 · Compare with the model's own past.** For each grid cell and forecast day, the forecast is compared with
3,844 past GEFS forecasts for the same lead day and season (±15 days, 2021–2024; 2025 held out). The
**Extreme Forecast Index** (EFI, ECMWF's method) says how unusual the forecast is for *this* model, which
works even when the model is too dry in absolute millimetres. On 2021–24, though, GEFS's plain mean rain picked out
heavy-rain days better than the EFI (see Verification).

**3 · Taluka proposals.** Cells are aggregated to Nanded's 16 talukas (OpenStreetMap boundaries). Each taluka
gets a proposed IMD colour from the IMD rain thresholds (share of members) or the EFI, whichever is higher,
with a plain reason in English and Marathi.

**4 · Forecaster decides.** Nothing goes out automatically. The forecaster approves or rejects each proposal;
approved ones are exported as CAP 1.2 alerts (the format used by India's Sachet / NDMA common alerting
system), marked status=Test while in shadow mode.

**5 · Verify.** Every proposal is scored against IMD's observed gridded rainfall.

Runs on a student laptop: a month's replay (25 runs × 10 days × 16 talukas) takes about 20 seconds on four cores.
""")
