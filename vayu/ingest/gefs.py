"""NOAA GEFS (v12) ensemble forecasts from dynamical.org -> one Zarr per 00 UTC initialisation date.

Why: NCMRWF has no August 2025 in TIGGE, and IMD's real-time grid shows August held Nanded's heaviest
2025 rain (15-18 and 28-29 Aug). GEFS covers it.

Source: dynamical.org "NOAA GEFS forecast, 35 day" (Icechunk/Zarr on AWS, public, no login), CC BY 4.0.
Attribute: "NOAA GEFS via dynamical.org". 31 members (0 = control), 00 UTC runs from 2020-10-01,
0.25° grid, lead times 3-hourly to 240 h then 6-hourly. Only the Maharashtra crop and the first
10 days are read, so each init date is a few MB over the network.

Output matches vayu.ingest.grib (same variables, dims and attrs) so the rest of the pipeline is shared:
data/zarr/gefs/<YYYY-MM-DD>.zarr with rain24 (mm) and tmax (deg C), shaped (member, lead_day, lat, lon).

Scoring rule: GEFS forecasts must be compared with a GEFS model climate (GEFS 2021-2024 from the same
store), never with NCMRWF's.
"""

from __future__ import annotations

import datetime as dt
import shutil
import time
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import xarray as xr

ATTRIBUTION = "NOAA GEFS via dynamical.org, CC BY 4.0"
N_DAYS = 10


@lru_cache(maxsize=2)
def open_store(url: str) -> xr.Dataset:
    """The store as it was when first opened (fine for past dates; live mode needs open_fresh)."""
    return open_fresh(url)


def open_fresh(url: str) -> xr.Dataset:
    import icechunk

    repo = icechunk.Repository.open(icechunk.http_storage(url))
    return xr.open_zarr(repo.readonly_session("main").store, chunks=None)


def read_init(ds: xr.Dataset, init_date: dt.date, area: dict[str, float], max_lead_h: int = 24 * N_DAYS) -> xr.Dataset:
    """Precipitation rate and Tmax for one 00 UTC run, cropped, leads 0..max_lead_h, loaded into memory."""
    t = np.datetime64(f"{init_date.isoformat()}T00")
    if t not in ds["init_time"].values:
        raise KeyError(f"GEFS has no 00 UTC run for {init_date}")
    lat = ds["latitude"].values
    lat_slice = slice(area["north"], area["south"]) if lat[0] > lat[-1] else slice(area["south"], area["north"])
    sub = ds[["precipitation_surface", "maximum_temperature_2m"]].sel(
        init_time=t, latitude=lat_slice, longitude=slice(area["west"], area["east"]),
        lead_time=slice(pd.Timedelta(0), pd.Timedelta(hours=max_lead_h)),
    )
    return sub.load()


def to_daily(sub: xr.Dataset, n_days: int = N_DAYS) -> xr.Dataset:
    """Rate (mm/s, average since previous step) -> 24 h totals; step maxima -> daily Tmax. 00-00 UTC days."""
    lead_h = (sub["lead_time"].values / np.timedelta64(1, "h")).astype(int)
    step_s = np.diff(lead_h, prepend=lead_h[0]) * 3600.0
    rain_parts, tmax_parts = [], []
    for d in range(1, n_days + 1):
        idx = np.where((lead_h > 24 * (d - 1)) & (lead_h <= 24 * d))[0]
        if idx.size == 0 or lead_h[idx].max() < 24 * d:
            break
        rate = sub["precipitation_surface"].isel(lead_time=idx)
        w = xr.DataArray(step_s[idx], dims="lead_time")
        rain_parts.append((rate * w).sum("lead_time", skipna=False))
        tmax_parts.append(sub["maximum_temperature_2m"].isel(lead_time=idx).max("lead_time", skipna=False))
    days = np.arange(1, len(rain_parts) + 1)
    rain = xr.concat(rain_parts, dim="lead_day").assign_coords(lead_day=days).clip(min=0.0)
    tmax = xr.concat(tmax_parts, dim="lead_day").assign_coords(lead_day=days)
    out = xr.Dataset({"rain24": rain, "tmax": tmax}).rename(ensemble_member="member")
    out = out.drop_vars([c for c in out.coords if c not in ("member", "lead_day", "latitude", "longitude")])
    out = out.sortby("latitude").transpose("member", "lead_day", "latitude", "longitude")
    out["rain24"].attrs.update(units="mm", long_name="24 h rain, 00-00 UTC")
    out["tmax"].attrs.update(units="degC", long_name="daily maximum 2 m temperature")
    return out


def gefs_to_zarr(cfg: dict[str, Any], init_date: dt.date, zarr_dir: Path, overwrite: bool = False) -> Path:
    path = zarr_dir / "gefs" / f"{init_date.isoformat()}.zarr"
    if path.exists() and not overwrite:
        return path
    g = cfg["gefs"]
    daily = to_daily(read_init(open_store(g["store_url"]), init_date, cfg["area"][g["area"]], g["max_lead_hours"]))
    valid = pd.to_datetime([init_date + dt.timedelta(days=int(d)) for d in daily.lead_day.values])
    n_members = (~daily.rain24.isnull().all(("latitude", "longitude"))).sum("member")
    daily = daily.assign_coords(valid_date=("lead_day", valid), members_available=n_members)
    daily.attrs.update(init_date=init_date.isoformat(), source="NOAA GEFS v12 (dynamical.org noaa-gefs-forecast-35-day)",
                       members=int(daily.sizes["member"]), licence=ATTRIBUTION)
    # Write to a temporary name and rename when complete, so an interrupted run never leaves a
    # half-written store that a later run would skip as "already downloaded".
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".partial")
    if tmp.exists():
        shutil.rmtree(tmp)
    daily.to_zarr(tmp, mode="w")
    if path.exists():
        shutil.rmtree(path)
    tmp.rename(path)
    return path


def download_many(cfg: dict[str, Any], dates: list[dt.date], zarr_dir: Path, retries: int = 4,
                  wait_s: float = 30.0, log=print) -> list[dt.date]:
    """Download many init dates; retry each with growing waits (network drops, laptop sleep), skip a
    date that keeps failing, and return the failed dates. Already-downloaded dates are skipped."""
    failed: list[dt.date] = []
    for i, d in enumerate(dates, 1):
        for attempt in range(1, retries + 1):
            try:
                path = gefs_to_zarr(cfg, d, zarr_dir)
                log(f"  [{i}/{len(dates)}] {path}")
                break
            except KeyError as e:          # the store has no run for this date: retrying won't help
                log(f"  [{i}/{len(dates)}] {d}: {e}")
                failed.append(d)
                break
            except Exception as e:  # noqa: BLE001 - network/storage errors from icechunk
                if attempt == retries:
                    log(f"  [{i}/{len(dates)}] {d}: FAILED after {retries} attempts ({type(e).__name__})")
                    failed.append(d)
                else:
                    pause = wait_s * 2 ** (attempt - 1)
                    log(f"  [{i}/{len(dates)}] {d}: attempt {attempt} failed ({type(e).__name__}); retrying in {pause:.0f}s")
                    time.sleep(pause)
    return failed
