"""VAYU-DRISHTI forecaster review dashboard (Streamlit).

    uv run streamlit run dashboard/app.py

Until real replays exist this shows SYNTHETIC data, with a banner saying so.
Flow: map of EFI + unit colours -> table of proposals -> forecaster approves/rejects -> CAP 1.2 download.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from matplotlib.colors import ListedColormap

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vayu.alert.cap import build_alert  # noqa: E402
from vayu.alert.reasons import Proposal  # noqa: E402
from vayu.config import load_config  # noqa: E402
from vayu.demo import synthetic_case  # noqa: E402

IMD_RGB = {"green": "#2e7d32", "yellow": "#fbc02d", "orange": "#ef6c00", "red": "#c62828"}

st.set_page_config(page_title="VAYU-DRISHTI", layout="wide")
cfg = load_config()

st.title("VAYU-DRISHTI · forecaster review")
lang = st.sidebar.radio("Reason language / भाषा", ["English", "मराठी"], horizontal=True)
lead = st.sidebar.slider("Forecast day", 1, 10, 3)
seed = st.sidebar.number_input("Synthetic seed", value=7, step=1)

case = synthetic_case(cfg, seed=int(seed), lead_day=lead)
if case["synthetic"]:
    st.warning("SYNTHETIC DATA: made-up forecast for testing the interface. Not a result."
               + ("" if case["talukas"] is not None else " Run `vayu boundaries` to use the real Nanded talukas."))

rows = pd.DataFrame(case["rows"])
if "decisions" not in st.session_state:
    st.session_state.decisions = {}

left, right = st.columns([3, 2])

with left:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    lon, lat = case["lon"], case["lat"]
    im = axes[0].pcolormesh(lon, lat, case["efi"], cmap="RdBu_r", vmin=-1, vmax=1, shading="auto")
    axes[0].set_title(f"EFI, 24 h rain, day {lead}")
    fig.colorbar(im, ax=axes[0], fraction=0.046)

    talukas = case["talukas"]
    if talukas is not None:
        talukas.boundary.plot(ax=axes[0], color="k", linewidth=0.6)
        talukas.assign(c=[IMD_RGB[c] for c in rows["colour"]]).plot(
            ax=axes[1], color=[IMD_RGB[c] for c in rows["colour"]], edgecolor="white", linewidth=0.8)
        for (_, t), name in zip(talukas.iterrows(), talukas["name"]):
            pt = t.geometry.representative_point()
            axes[1].annotate(name, (pt.x, pt.y), ha="center", va="center", fontsize=6.5, color="black")
        axes[1].set_title("Proposed colour per taluka")
    else:
        colour_idx = {"green": 0, "yellow": 1, "orange": 2, "red": 3}
        unit_colour = np.full(case["mask"].shape, np.nan)
        for u, c in enumerate(rows["colour"]):
            unit_colour[case["mask"] == u] = colour_idx[c]
        cmap = ListedColormap([IMD_RGB[c] for c in ("green", "yellow", "orange", "red")])
        axes[1].pcolormesh(lon, lat, unit_colour, cmap=cmap, vmin=-0.5, vmax=3.5, shading="auto")
        axes[1].set_title("Proposed colour per demo unit")
    for ax in axes:
        ax.set_xlabel("lon"); ax.set_ylabel("lat"); ax.set_aspect("equal")
    st.pyplot(fig)
    if talukas is not None:
        st.caption("Taluka boundaries © OpenStreetMap contributors, ODbL 1.0.")

with right:
    st.subheader("Proposals")
    reason_col = "reason_mr" if lang == "मराठी" else "reason_en"
    for i, r in rows.iterrows():
        if r["colour"] == "green":
            continue
        key = f"{r['unit']}|{r['valid_date']}"
        decision = st.session_state.decisions.get(key, "pending")
        with st.container(border=True):
            unit_label = r["unit_mr"] if (lang == "मराठी" and r["unit_mr"]) else r["unit"]
            st.markdown(f"**{unit_label}** · :{'red' if r['colour']=='red' else 'orange'}[{r['colour'].upper()}] · {decision}")
            st.caption(r[reason_col])
            c1, c2 = st.columns(2)
            if c1.button("Approve", key=f"a{i}"):
                st.session_state.decisions[key] = "approved"; st.rerun()
            if c2.button("Reject", key=f"r{i}"):
                st.session_state.decisions[key] = "rejected"; st.rerun()

    approved = [r for _, r in rows.iterrows() if st.session_state.decisions.get(f"{r['unit']}|{r['valid_date']}") == "approved"]
    if approved:
        reviewer = st.text_input("Reviewer name", value="")
        xml_parts = []
        for r in approved:
            prop = Proposal(**{k: r[k] for k in Proposal.__dataclass_fields__})
            xml_parts.append(build_alert(prop, cfg["cap"]["sender"], dt.datetime.now(ZoneInfo("Asia/Kolkata")),
                                         status=cfg["cap"]["status"], languages=tuple(cfg["cap"]["languages"]),
                                         approved_by=reviewer or None))
        st.download_button("Download first approved alert (CAP 1.2, status=Test)", xml_parts[0],
                           file_name="vayu_alert_cap12.xml", mime="application/xml")

with st.expander("All units"):
    st.dataframe(rows.drop(columns=["reason_en", "reason_mr"]), use_container_width=True)
