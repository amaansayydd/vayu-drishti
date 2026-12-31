"""Replay an event: EFI/SOT against the model's own climate and taluka colour proposals for every run.

    uv run vayu replay --event monsoon_2025_aug

For each initialisation date T of the event and each lead day d, the model climate is that model's
own forecasts for the SAME lead day d, from runs initialised within ±half_window days of T's calendar
date in the climate years (target year held out). For GEFS: 4 years × 31 runs × 31 members = 3,844
values per grid cell. Rain only for now (Tmax/heatwave is a pre-monsoon hazard, not August's).

Outputs (under data/outputs/replay/<source>/<event>/):
- <init>.nc          efi, sot, ensemble mean, P(≥ each IMD threshold), climate Q50/Q90/Q99 per lead day
- talukas.csv        one row per init × lead day × taluka: proposal colour, `colour_efi` (what the old EFI rule
                     would give), member probabilities,
                     EFI (max and mean over the taluka's cells), ensemble-mean rain, English/Marathi reasons

compare_with_imd() joins talukas.csv to the IMD real-time taluka series for verification.
"""

from __future__ import annotations

import datetime as dt
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import xarray as xr

from vayu.alert.aggregate import unit_masks_3d, unit_stat
from vayu.climate.model_climate import climate_dates, low_confidence, parse_dates
from vayu.detect.efi import quantile_levels, sot
from vayu.pipeline import propose_rain


def event_dates(cfg: dict[str, Any], event: str) -> list[dt.date]:
    start, end = (dt.date.fromisoformat(x) for x in cfg["events"][event]["init_dates"])
    return [start + dt.timedelta(days=k) for k in range((end - start).days + 1)]


def source_settings(cfg: dict[str, Any], event: str) -> tuple[str, dict[str, Any]]:
    src = cfg["events"][event].get("source", cfg["tigge"]["origin"])
    climate = cfg["gefs"]["climate"] if src == "gefs" else cfg["tigge"]["climate"]
    return src, climate


@lru_cache(maxsize=512)
def _rain(path: Path) -> np.ndarray:
    """rain24 (member, lead_day, lat, lon) as float32, cached: climate runs are shared by nearby init dates."""
    return xr.open_zarr(path)["rain24"].values.astype(np.float32)


def run_climate(zarr_dir: Path, init: dt.date, climate: dict[str, Any]) -> tuple[list[Path], list[dt.date]]:
    """Climate run paths for `init`, and the climate dates that are missing on disk."""
    dates = climate_dates(init, climate["years"], climate["half_window_days"], parse_dates(climate["upgrade_splits"]))
    paths = [zarr_dir / f"{d.isoformat()}.zarr" for d in dates]
    missing = [d for d, p in zip(dates, paths) if not p.exists()]
    return [p for p in paths if p.exists()], missing


def climate_for_lead(paths: list[Path], lead_index: int, n_q: int) -> dict[str, Any]:
    pooled = np.concatenate([_rain(p)[:, lead_index] for p in paths], axis=0)   # (runs*members, lat, lon)
    pooled = pooled[~np.all(np.isnan(pooled), axis=(1, 2))]
    qs = np.nanquantile(pooled, np.r_[quantile_levels(n_q), 0.5, 0.9, 0.99], axis=0)
    return {"q": qs[:n_q], "q50": qs[n_q], "q90": qs[n_q + 1], "q99": qs[n_q + 2], "n": pooled.shape[0]}


def replay_init(cfg: dict[str, Any], init: dt.date, zarr_dir: Path, climate: dict[str, Any], talukas,
                n_q: int = 100, max_lead: int | None = None, source: str = "gefs") -> tuple[xr.Dataset, list[dict[str, Any]]]:
    fc = xr.open_zarr(zarr_dir / f"{init.isoformat()}.zarr").isel(lead_day=slice(0, max_lead)).load()
    clim_paths, missing = run_climate(zarr_dir, init, climate)
    if not clim_paths:
        raise FileNotFoundError(f"No model-climate runs on disk for {init}; run `vayu climate` first")
    lat, lon = fc["latitude"].values, fc["longitude"].values
    mask = unit_masks_3d(talukas, lon, lat)
    names = list(talukas["name"])
    names_mr = list(talukas["name_mr"]) if "name_mr" in talukas else [None] * len(names)
    thresholds = cfg["hazards"]["rain_24h_mm"]

    fields: dict[str, list[np.ndarray]] = {k: [] for k in ("efi", "sot", "ens_mean", "clim_q50", "clim_q90", "clim_q99")}
    fields.update({f"p_{c}": [] for c in thresholds})
    rows: list[dict[str, Any]] = []
    for li, d in enumerate(fc["lead_day"].values):
        rain = fc["rain24"].isel(lead_day=li).values
        rain = rain[~np.all(np.isnan(rain), axis=(1, 2))]
        c = climate_for_lead(clim_paths, li, n_q)
        valid = rain_day(init, int(d)).isoformat()
        efi_f, props = propose_rain(rain, c["q"], mask, names, names_mr, cfg, valid, int(d), source)
        sot_f = sot(rain, c["q90"], c["q99"])
        ens_mean = np.nanmean(rain, axis=0)
        efi_mean = unit_stat(efi_f, mask, len(names), "mean")
        sot_max = unit_stat(sot_f, mask, len(names), "max")
        rain_mean = unit_stat(ens_mean, mask, len(names), "mean")
        q99_mean = unit_stat(c["q99"], mask, len(names), "mean")
        for u, r in enumerate(props):
            r.update(init_date=init.isoformat(), efi_mean=_f(efi_mean[u]), sot_max=_f(sot_max[u]),
                     ens_mean_mm=_f(rain_mean[u]), clim_q99_mm=_f(q99_mean[u]), clim_samples=c["n"],
                     low_confidence=low_confidence(len(clim_paths), rain.shape[0]))
        rows.extend(props)
        for k, v in (("efi", efi_f), ("sot", sot_f), ("ens_mean", ens_mean),
                     ("clim_q50", c["q50"]), ("clim_q90", c["q90"]), ("clim_q99", c["q99"])):
            fields[k].append(v)
        for cat, thr in thresholds.items():
            fields[f"p_{cat}"].append((rain >= thr).mean(axis=0))

    dims = ("lead_day", "latitude", "longitude")
    ds = xr.Dataset({k: (dims, np.stack(v).astype(np.float32)) for k, v in fields.items()},
                    coords={"lead_day": fc["lead_day"].values, "latitude": lat, "longitude": lon,
                            "rain_day": ("lead_day", pd.to_datetime([rain_day(init, int(d)) for d in fc["lead_day"].values]))})
    ds.attrs.update(init_date=init.isoformat(), source=fc.attrs.get("source", ""), licence=fc.attrs.get("licence", ""),
                    climate_runs=len(clim_paths), climate_missing=",".join(m.isoformat() for m in missing),
                    note="EFI/SOT against the model's own climate (same lead day, ±window, target year held out)")
    return ds, rows


def rain_day(init: dt.date, lead_day: int) -> dt.date:
    """Calendar date a lead day's 24 h rain belongs to. Lead day d covers 00 UTC (d-1) .. 00 UTC d after
    init, i.e. 05:30 IST on the rain day to 05:30 IST the next morning, so it is labelled with the day
    it STARTS. IMD's real-time grid ends its 24 h at 08:30 IST, but which date it stamps (start or end
    day) is not confirmed by IMD. Day-1 correlations favour the END day (IMD date = rain day + 1) in all of
    2021-24 and in all three 2025 replays; until IMD confirms it, match observations within ±1 day (compare_with_imd(..., day_shift)).
    """
    return init + dt.timedelta(days=lead_day - 1)


def _f(x: float) -> float | None:
    return None if np.isnan(x) else round(float(x), 3)


def _replay_to_file(args: tuple) -> tuple[dt.date, int, list[dict[str, Any]]]:
    """One init date in a worker process: write its fields, return the number of climate runs and the rows."""
    cfg, init, zarr_dir, climate, talukas, n_q, max_lead, out, src = args
    ds, r = replay_init(cfg, init, zarr_dir, climate, talukas, n_q, max_lead, src)
    ds.to_netcdf(out)
    return init, int(ds.attrs["climate_runs"]), r


def replay_event(cfg: dict[str, Any], event: str, zarr_root: Path, out_root: Path, talukas, log=print,
                 jobs: int = 4) -> Path:
    """Replay every init date of an event, `jobs` dates at a time (each date is independent)."""
    src, climate = source_settings(cfg, event)
    zarr_dir = zarr_root / src
    out_dir = out_root / "replay" / src / event
    out_dir.mkdir(parents=True, exist_ok=True)
    n_q = int(cfg.get("efi", {}).get("n_quantiles", 100))
    rows: list[dict[str, Any]] = []
    tasks = []
    for init in event_dates(cfg, event):
        if (zarr_dir / f"{init.isoformat()}.zarr").exists():
            tasks.append((cfg, init, zarr_dir, climate, talukas, n_q, cfg["events"][event].get("max_lead"), out_dir / f"{init.isoformat()}.nc", src))
        else:
            log(f"  {init}: no forecast on disk, skipped")
    # Contiguous chunks: neighbouring dates share most of their climate runs, so each worker's cache stays warm.
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        done = pool.map(_replay_to_file, tasks, chunksize=max(1, -(-len(tasks) // jobs)))
        for i, (init, n_runs, r) in enumerate(done, 1):
            rows.extend(r)
            top = max(r, key=lambda x: x["ens_mean_mm"] if x["ens_mean_mm"] is not None else -9)
            log(f"  [{i}/{len(tasks)}] {init}: climate {n_runs} runs; wettest taluka forecast "
                f"{top['ens_mean_mm']:.0f} mm ({top['unit']}, day {top['lead_day']}, valid {top['valid_date']})")
    df = pd.DataFrame(rows)
    csv = out_dir / "talukas.csv"
    df.to_csv(csv, index=False)
    return csv


def compare_with_imd(replay: pd.DataFrame, imd: pd.DataFrame, day_shift: int = 0) -> pd.DataFrame:
    """Join forecasts to IMD taluka rain. IMD's date for a forecast valid on D is D + day_shift
    (the IMD date-stamp convention is unverified; see vayu.verify.imd_obs)."""
    obs = imd.rename(columns={"taluka": "unit", "mean_mm": "imd_mean_mm", "max_cell_mm": "imd_max_cell_mm"}).copy()
    obs["valid_date"] = (pd.to_datetime(obs["date"]) - pd.Timedelta(days=day_shift)).dt.strftime("%Y-%m-%d")
    return replay.merge(obs[["valid_date", "unit", "imd_mean_mm", "imd_max_cell_mm"]], on=["valid_date", "unit"], how="left")


def best_day_shift(replay: pd.DataFrame, imd: pd.DataFrame, shifts=(-1, 0, 1), lead_day: int = 1) -> dict[int, float]:
    """Correlation of day-1 ensemble-mean taluka rain with IMD taluka rain for each date alignment.
    An empirical check of the date convention: the right shift should correlate best."""
    out = {}
    day1 = replay[replay["lead_day"] == lead_day]
    for s in shifts:
        m = compare_with_imd(day1, imd, s).dropna(subset=["ens_mean_mm", "imd_mean_mm"])
        out[s] = float(np.corrcoef(m["ens_mean_mm"], m["imd_mean_mm"])[0, 1]) if len(m) > 2 else float("nan")
    return out


def verify(replay: pd.DataFrame, imd: pd.DataFrame, threshold_mm: float = 64.5, tolerance_days: int = 1,
           flag: "str | pd.Series" = "colour") -> pd.DataFrame:
    """POD/FAR per lead day for taluka proposals against IMD heavy rain (taluka area mean ≥ threshold).

    `flag="colour"`: any non-green proposal; `flag="colour_efi"`: the old EFI rule; `flag="absolute"`: the fixed-threshold rule alone (P(heavy) ≥ 0.5);
    or a boolean Series aligned with `replay` (a candidate warning rule, see vayu.tune).
    Because IMD's date stamp is unverified, a forecast for rain day D counts as a hit if IMD is heavy on
    any date D-tol..D+tol (same taluka), and an observed heavy day is a miss only if no forecast of that
    lead flags the taluka within the same window.
    """
    obs = imd[imd["mean_mm"] >= threshold_mm][["date", "taluka"]]
    heavy = {(r.taluka, pd.Timestamp(r.date)) for r in obs.itertuples()}
    df = replay.copy()
    df["d"] = pd.to_datetime(df["valid_date"])
    if isinstance(flag, pd.Series):
        df["f"] = flag.to_numpy(dtype=bool)
    else:
        df["f"] = (df[flag] != "green") if flag in ("colour", "colour_efi") else (df["p_heavy"] >= 0.5)
    lo, hi = df["d"].min(), df["d"].max()
    shifts = [pd.Timedelta(days=k) for k in range(-tolerance_days, tolerance_days + 1)]
    rows = []
    for lead, g in df.groupby("lead_day"):
        flagged = {(r.unit, r.d) for r in g.itertuples() if r.f}
        covered = {(r.unit, r.d) for r in g.itertuples()}
        hits_f = sum(any((u, d + s) in heavy for s in shifts) for u, d in flagged)
        events = [(u, d) for u, d in heavy if lo <= d <= hi and any((u, d - s) in covered for s in shifts)]
        detected = sum(any((u, d - s) in flagged for s in shifts) for u, d in events)
        rows.append({"lead_day": lead, "flags": len(flagged), "flags_near_heavy_rain": hits_f,
                     "heavy_taluka_days": len(events), "detected": detected,
                     "POD": detected / len(events) if events else np.nan,
                     "FAR": 1 - hits_f / len(flagged) if flagged else np.nan})
    return pd.DataFrame(rows)


def verify_district(replay: pd.DataFrame, imd: pd.DataFrame, threshold_mm: float = 64.5,
                    tolerance_days: int = 1, column: str = "colour") -> pd.DataFrame:
    """District-level POD/FAR per lead day, the way district warnings are judged: a district-day is
    warned if any taluka is non-green in `column`, and an event if IMD shows heavy rain in any taluka. Same ±tol-day
    window as `verify`. Days after the last IMD date are left out."""
    obs = imd.assign(date=pd.to_datetime(imd["date"]))
    heavy_dates = set(obs.loc[obs["mean_mm"] >= threshold_mm, "date"])
    last_obs = obs["date"].max()
    df = replay.assign(d=pd.to_datetime(replay["valid_date"]), f=replay[column] != "green")
    shifts = [pd.Timedelta(days=k) for k in range(-tolerance_days, tolerance_days + 1)]
    rows = []
    for lead, g in df.groupby("lead_day"):
        warned = g.groupby("d")["f"].any()
        warned = warned[warned.index <= last_obs]
        event = pd.Series({d: any(d + s in heavy_dates for s in shifts) for d in warned.index}, dtype=bool)
        hits, fa, miss = int((warned & event).sum()), int((warned & ~event).sum()), int((~warned & event).sum())
        rows.append({"lead_day": lead, "district_days_warned": int(warned.sum()), "hits": hits,
                     "false_alarms": fa, "misses": miss,
                     "POD": hits / (hits + miss) if hits + miss else np.nan,
                     "FAR": fa / (hits + fa) if hits + fa else np.nan})
    return pd.DataFrame(rows)
