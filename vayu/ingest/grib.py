"""GRIB (TIGGE via ECDS) -> one Zarr per 00 UTC initialisation date, with daily fields.

Reads the monthly files written by vayu.ingest.tigge:
    data/raw/<origin>/<run>/<variable>/<YYYY-MM>_d<first>-<last>_<cf|pf>.grib

Output variables, all shaped (member, lead_day, latitude, longitude):
- rain24: 24 h rain in mm for forecast days 1..10 (00-00 UTC days; IMD's day ends 03 UTC — see config)
- tmax:   daily maximum 2 m temperature in deg C

Members: 0 = control, then the 00 UTC perturbed members, then the previous day's 12 UTC perturbed
members (lagged), re-aligned to the same valid times. NCMRWF stops at +240 h, so the lagged members
cannot cover forecast day 10: they are NaN there and day 10 has only the 00 UTC members.
Member counts are read from the files, not assumed (NCMRWF metadata says 11 perturbed + control,
the ECDS cost estimate implies 13 per field — check with `vayu inspect`).
"""

from __future__ import annotations

import datetime as dt
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from vayu.ingest.tigge import month_files

N_DAYS = 10


@lru_cache(maxsize=32)
def _open(path: str) -> xr.DataArray:
    ds = xr.open_dataset(path, engine="cfgrib", backend_kwargs={"indexpath": ""})
    (name,) = list(ds.data_vars)
    da = ds[name]
    if "number" not in da.dims:
        da = da.expand_dims(number=[int(da.coords.get("number", 0))])
    if "time" not in da.dims:
        da = da.expand_dims(time=[da.coords["time"].values])
    keep = {"number", "time", "step", "latitude", "longitude"}
    return da.drop_vars([c for c in da.coords if c not in keep])


def _run(raw_dir: Path, origin: str, run: str, var: str, init: dt.datetime, ftype: str) -> xr.DataArray | None:
    t = np.datetime64(init)
    for p in month_files(raw_dir, origin, run, var, init.year, init.month, ftype):
        da = _open(str(p))
        if t in da["time"].values:
            return da.sel(time=t).drop_vars("time")
    return None


def _hours(step: xr.DataArray) -> np.ndarray:
    return (step.values / np.timedelta64(1, "h")).astype(int)


def _members(raw_dir: Path, origin: str, var: str, init_date: dt.date, lag_offset_h: int) -> xr.DataArray:
    t00 = dt.datetime.combine(init_date, dt.time(0))
    cf = _run(raw_dir, origin, "00", var, t00, "control_forecast")
    pf = _run(raw_dir, origin, "00", var, t00, "perturbed_forecast")
    if cf is None or pf is None:
        raise FileNotFoundError(f"No 00 UTC {var} data for {init_date} in {raw_dir / origin} (run `vayu fetch` first)")
    parts = [cf, pf]
    n_pert = int(pf["number"].max())
    lag = _run(raw_dir, origin, "12", var, t00 - dt.timedelta(hours=lag_offset_h), "perturbed_forecast")
    if lag is not None:
        h = _hours(lag["step"]) - lag_offset_h
        lag = lag.assign_coords(step=pd.to_timedelta(h, unit="h"), number=lag["number"].values + n_pert)
        parts.append(lag.sel(step=lag["step"] >= pd.Timedelta(0)))
    # Outer join on step: lagged members are NaN where their run has ended (day 10 for NCMRWF).
    return xr.concat(parts, dim="number", join="outer").rename(number="member")


def _at(da: xr.DataArray, hour: int) -> xr.DataArray:
    return da.sel(step=pd.Timedelta(hours=hour))


def daily_rain(tp: xr.DataArray) -> xr.DataArray:
    """tp accumulated from step 0 (kg m-2 = mm, or metres) -> 24 h totals in mm for days 1..N."""
    hours = set(_hours(tp["step"]).tolist())
    vals = []
    for d in range(1, N_DAYS + 1):
        a, b = 24 * (d - 1), 24 * d
        if a not in hours or b not in hours:
            break
        vals.append(_at(tp, b) - _at(tp, a))
    out = xr.concat(vals, dim="lead_day").assign_coords(lead_day=np.arange(1, len(vals) + 1))
    if tp.attrs.get("units", "") in ("m", "metres"):
        out = out * 1000.0
    return out.clip(min=0.0).rename("rain24")


def daily_tmax(mx2t6: xr.DataArray) -> xr.DataArray:
    """6-hourly max 2 m temperature (K) -> daily max in deg C for days 1..N (NaN if any 6 h block is missing)."""
    hours = _hours(mx2t6["step"])
    vals = []
    for d in range(1, N_DAYS + 1):
        sel = (hours > 24 * (d - 1)) & (hours <= 24 * d)
        if sel.sum() < 4:
            break
        vals.append(mx2t6.isel(step=np.where(sel)[0]).max("step", skipna=False))
    out = xr.concat(vals, dim="lead_day").assign_coords(lead_day=np.arange(1, len(vals) + 1))
    return (out - 273.15).rename("tmax")


def grib_to_zarr(raw_dir: Path, zarr_dir: Path, init_date: dt.date, origin: str = "ncmrwf",
                 lag_offset_h: int = 12) -> Path:
    tp = _members(raw_dir, origin, "tp", init_date, lag_offset_h)
    mx = _members(raw_dir, origin, "mx2t6", init_date, lag_offset_h)
    out = xr.Dataset({"rain24": daily_rain(tp), "tmax": daily_tmax(mx)}, attrs={})
    out = out.transpose("member", "lead_day", "latitude", "longitude")
    valid = pd.to_datetime([init_date + dt.timedelta(days=int(d)) for d in out.lead_day.values])
    n_members = (~out.rain24.isnull().all(("latitude", "longitude"))).sum("member")
    out = out.assign_coords(valid_date=("lead_day", valid), members_available=n_members)
    out.attrs.update(init_date=init_date.isoformat(), source=f"TIGGE {origin} via ECDS", members=int(out.sizes["member"]),
                     licence="CC BY-NC 4.0 (NCMRWF/IMD data in TIGGE): non-commercial use, acknowledge NCMRWF")
    path = zarr_dir / origin / f"{init_date.isoformat()}.zarr"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_zarr(path, mode="w")
    return path


def inspect(path: Path) -> str:
    """Summary of one downloaded GRIB: members, base times, steps, grid. Use it on the first file."""
    da = _open(str(path))
    lat, lon = da["latitude"].values, da["longitude"].values
    return (
        f"{path}\n  members: {da['number'].values.tolist()}\n  base times: {len(da['time'])} "
        f"({str(da['time'].values[0])[:16]} .. {str(da['time'].values[-1])[:16]})\n"
        f"  steps (h): {_hours(da['step']).min()}..{_hours(da['step']).max()} ({da.sizes['step']} steps)\n"
        f"  grid: {lat.size} lat x {lon.size} lon, dlat {abs(np.diff(lat)).mean():.3f}, dlon {abs(np.diff(lon)).mean():.3f}\n"
        f"  units: {da.attrs.get('units', '?')}"
    )
