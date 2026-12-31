"""Bias-corrected millimetre rule: the fairer rival to the EFI. Protocol: docs/corrected_mm_rule.md.

    uv run vayu corrected-mm                 correction fitted on 2021-24, all monsoon days (the main version)
    uv run vayu corrected-mm --fit window    2021-24, only days within ±15 days of the forecast date, like the EFI
    uv run vayu corrected-mm --fit august    August 2025 only (the first version)

GEFS rains too little at 25 km, so members almost never reach IMD's 64.5 mm and the fixed rule never fires.
Quantile matching fixes that: on the fitting period, find the forecast amount that members reach exactly as
often as IMD's taluka means reach 64.5 mm. "At least that much raw rain" is then what "at least 64.5 mm" means
after correction. Only the two distributions are compared, never matching dates, so IMD's unverified date stamp
does not enter the fit.

A member's taluka rain is its wettest cell in the taluka, as in the fixed rule (`unit_probabilities`).
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import xarray as xr

from vayu.alert.aggregate import unit_masks_3d
from vayu.climate.model_climate import climate_dates
from vayu.replay import event_dates, rain_day, source_settings

CSV_NAME = "corrected_mm.csv"


def member_taluka_rain(cfg: dict[str, Any], event: str, zarr_root: Path, talukas, leads=(1, 2, 3),
                       inits: list[dt.date] | None = None) -> pd.DataFrame:
    """One row per init × lead day × taluka; `members` holds each member's wettest-cell rain (mm).
    `inits` replaces the event's own dates (used for the climate years)."""
    src, _ = source_settings(cfg, event)
    names, mask, rows = list(talukas["name"]), None, []
    for init in event_dates(cfg, event) if inits is None else inits:
        path = zarr_root / src / f"{init.isoformat()}.zarr"
        if not path.exists():
            continue
        rain = xr.open_zarr(path)["rain24"].sel(lead_day=list(leads)).load()
        if mask is None:
            mask = unit_masks_3d(talukas, rain["longitude"].values, rain["latitude"].values)
        for li, lead in enumerate(leads):
            v = rain.values[:, li]
            v = v[~np.all(np.isnan(v), axis=(1, 2))]
            for u, name in enumerate(names):
                rows.append({"init_date": init.isoformat(), "valid_date": rain_day(init, lead).isoformat(),
                             "lead_day": lead, "unit": name, "members": np.nanmax(v[:, mask[u]], axis=1)})
    return pd.DataFrame(rows)


def equivalent_raw_mm(members: np.ndarray, observed_mm: np.ndarray, threshold_mm: float) -> float:
    """Raw forecast amount reached as often as observations reach `threshold_mm` (inf if they never do)."""
    obs = np.asarray(observed_mm, float)
    share = float((obs[~np.isnan(obs)] >= threshold_mm).mean())
    return float(np.quantile(np.asarray(members, float).ravel(), 1 - share)) if share > 0 else float("inf")


def fit_equivalents(rain: pd.DataFrame, imd: pd.DataFrame, threshold_mm: float) -> dict[int, float]:
    """`equivalent_raw_mm` for each lead day, using IMD on the same set of dates as the forecasts."""
    out = {}
    for lead, g in rain.groupby("lead_day"):
        obs = imd.loc[imd["date"].isin(set(g["valid_date"])), "mean_mm"].to_numpy()
        out[int(lead)] = equivalent_raw_mm(np.concatenate(list(g["members"])), obs, threshold_mm)
    return out


def corrected_probability(rain: pd.DataFrame, equivalents: dict[int, float] | pd.Series) -> pd.Series:
    """Share of members at or above the corrected threshold in each row. `equivalents`: one per lead day, or one per row."""
    per_row = equivalents if isinstance(equivalents, pd.Series) else rain["lead_day"].astype(int).map(equivalents)
    return pd.Series([float((m >= t).mean()) for m, t in zip(rain["members"], per_row)], index=rain.index)


def climate_inits(years: list[int]) -> list[dt.date]:
    """Every run started in June-September of the climate years."""
    return [d.date() for y in years for d in pd.date_range(f"{y}-06-01", f"{y}-09-30")]


def window_equivalents(rain: pd.DataFrame, clim_rain: pd.DataFrame, clim_imd: pd.DataFrame, climate: dict[str, Any],
                       threshold_mm: float) -> pd.Series:
    """One corrected threshold per row, fitted on the climate years within ±half_window days of its init date."""
    fits = {}
    for init in rain["init_date"].unique():
        days = {d.isoformat() for d in climate_dates(dt.date.fromisoformat(init), climate["years"],
                                                     climate["half_window_days"])}
        fits[init] = fit_equivalents(clim_rain[clim_rain["init_date"].isin(days)], clim_imd, threshold_mm)
    return pd.Series([fits[i][int(d)] for i, d in zip(rain["init_date"], rain["lead_day"])], index=rain.index)


def matching_cutoff(p: np.ndarray, n_warnings: int, n_members: int) -> float:
    """Member share k/n whose warning count is closest to `n_warnings`; ties go to the stricter cut-off."""
    ks = np.arange(1, n_members + 1)
    gap = [abs(int((np.asarray(p) >= k / n_members - 1e-9).sum()) - n_warnings) for k in ks]
    return float(ks[len(ks) - 1 - int(np.argmin(gap[::-1]))] / n_members)


def auc(score: np.ndarray, event: np.ndarray) -> float:
    """Chance that an event day outranks a non-event day (ties count half). 0.5 = no skill."""
    from scipy.stats import rankdata

    e = np.asarray(event, bool)
    n1, n0 = int(e.sum()), int((~e).sum())
    if not n1 or not n0:
        return float("nan")
    return float((rankdata(score)[e].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def near_heavy(df: pd.DataFrame, imd: pd.DataFrame, threshold_mm: float, tolerance_days: int = 1) -> pd.Series:
    """True where IMD shows heavy rain in that taluka within ±tolerance days of the forecast's rain day."""
    h = imd[imd["mean_mm"] >= threshold_mm]
    heavy = {(u, pd.Timestamp(d) + pd.Timedelta(days=k)) for u, d in zip(h["taluka"], h["date"])
             for k in range(-tolerance_days, tolerance_days + 1)}
    return pd.Series([(u, pd.Timestamp(d)) in heavy for u, d in zip(df["unit"], df["valid_date"])], index=df.index)


def bootstrap_auc_difference(df: pd.DataFrame, a: str, b: str, event: str, block_days: int = 5, n: int = 2000,
                             seed: int = 0) -> tuple[float, float, float]:
    """AUC(a) − AUC(b) with a 95 % interval from resampling blocks of consecutive days (all talukas together),
    because taluka-days from one storm are not independent. `df` needs a `block_group` column (the replay)."""
    day = pd.to_datetime(df["valid_date"])
    start = day.groupby(df["block_group"]).transform("min")
    key = df["block_group"].astype(str) + "/" + ((day - start).dt.days // block_days).astype(str)
    idx = list(pd.Series(np.arange(len(df))).groupby(key.to_numpy()).apply(lambda s: s.to_numpy()))
    A, B, E = df[a].to_numpy(), df[b].to_numpy(), df[event].to_numpy(bool)
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(n):
        i = np.concatenate([idx[j] for j in rng.integers(len(idx), size=len(idx))])
        diffs.append(auc(A[i], E[i]) - auc(B[i], E[i]))
    lo, hi = np.nanpercentile(diffs, [2.5, 97.5])
    return auc(A, E) - auc(B, E), float(lo), float(hi)


def run(cfg: dict[str, Any], zarr_root: Path, out_root: Path, imd: pd.DataFrame, talukas, fit: str = "climate",
        clim_imd: pd.DataFrame | None = None) -> dict[str, Any]:
    """Fit the correction (`fit`: climate, window or august), choose the matched cut-off on August, score every replay.
    The main version (climate) also writes corrected_mm.csv beside each talukas.csv for the dashboard."""
    from vayu.replay import verify

    c, thr = cfg["corrected_mm"], float(cfg["hazards"]["rain_24h_mm"]["heavy"])
    events = [c["calibration_event"], *c["test_events"]]
    rains = {e: member_taluka_rain(cfg, e, zarr_root, talukas) for e in events}
    replays = {}
    for e in events:
        r = pd.read_csv(out_root / "replay" / source_settings(cfg, e)[0] / e / "talukas.csv")
        replays[e] = r[r["lead_day"].isin(rains[e]["lead_day"].unique())]

    if fit == "august":
        fitted = fit_equivalents(rains[events[0]], imd, thr)
        equivalents, used = {"August 2025": fitted}, {e: fitted for e in events}
    else:
        climate = source_settings(cfg, events[0])[1]
        clim = member_taluka_rain(cfg, events[0], zarr_root, talukas, inits=climate_inits(climate["years"]))
        if fit == "climate":
            fitted = fit_equivalents(clim, clim_imd, thr)
            equivalents, used = {"2021-24, June-September": fitted}, {e: fitted for e in events}
            for y in climate["years"]:                      # how steady the correction is from year to year
                one = clim[clim["init_date"].str.startswith(str(y))]
                equivalents[f"  {y} alone (not used)"] = fit_equivalents(one, clim_imd, thr)
        elif fit == "window":
            used = {e: window_equivalents(rains[e], clim, clim_imd, climate, thr) for e in events}
            equivalents = {f"{e} (median over dates)": used[e].groupby(rains[e]["lead_day"]).median().to_dict()
                           for e in events}
        else:
            raise ValueError(f"fit must be climate, window or august, not {fit!r}")
    data = {}
    for e in events:
        p = rains[e].assign(p_heavy_corrected=corrected_probability(rains[e], used[e])).drop(columns="members")
        m = replays[e].merge(p, on=["init_date", "valid_date", "lead_day", "unit"], how="left", validate="1:1")
        if m["p_heavy_corrected"].isna().any():
            raise ValueError(f"{e}: forecasts on disk do not match talukas.csv; rerun `vayu replay --event {e}`")
        data[e] = m.assign(near_heavy=near_heavy(m, imd, thr), block_group=e)

    cal1 = data[events[0]].query("lead_day == 1")
    cutoff = matching_cutoff(cal1["p_heavy_corrected"].to_numpy(), int((cal1["colour_efi"] != "green").sum()),
                             int(cal1["members_total"].iloc[0]))
    scores, aucs = [], []
    for e, m in data.items():
        m["warn_corrected_half"] = m["p_heavy_corrected"] >= 0.5
        m["warn_corrected_matched"] = m["p_heavy_corrected"] >= cutoff - 1e-9
        flags = {"EFI": "colour_efi", "fixed mm": "absolute", "corrected mm, half of members": m["warn_corrected_half"],
                 "corrected mm, matched warnings": m["warn_corrected_matched"]}
        for rule, f in flags.items():
            v = verify(m, imd, thr, flag=f)
            v["false"] = v["flags"] - v["flags_near_heavy_rain"]
            v["CSI"] = v["flags_near_heavy_rain"] / (v["flags"] + v["heavy_taluka_days"] - v["detected"])
            scores.append(v.assign(event=e, rule=rule))
        for lead, g in m.groupby("lead_day"):
            aucs.append({"event": e, "lead_day": lead, "n": len(g), "near_heavy": int(g["near_heavy"].sum()),
                         **{k: auc(g[s], g["near_heavy"]) for k, s in
                            (("EFI", "efi"), ("corrected mm", "p_heavy_corrected"), ("raw mean mm", "ens_mean_mm"))}})
        if fit != "climate":
            continue
        keep = ["init_date", "valid_date", "lead_day", "unit", "p_heavy_corrected", "warn_corrected_half",
                "warn_corrected_matched"]
        m[keep].to_csv(out_root / "replay" / source_settings(cfg, e)[0] / e / CSV_NAME, index=False)
    pooled = {}
    for label, ev in (("all three replays", events), ("two tests", events[1:])):
        d1 = pd.concat([data[e] for e in ev], ignore_index=True).query("lead_day == 1")
        pooled[label] = {"auc": {k: auc(d1[s], d1["near_heavy"]) for k, s in
                                 (("EFI", "efi"), ("corrected mm", "p_heavy_corrected"), ("raw mean mm", "ens_mean_mm"))},
                         "difference": bootstrap_auc_difference(d1, "efi", "p_heavy_corrected", "near_heavy")}
    return {"equivalents": equivalents, "cutoff": cutoff, "scores": pd.concat(scores, ignore_index=True),
            "auc": pd.DataFrame(aucs), "pooled": pooled}
