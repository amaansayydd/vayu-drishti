"""GRIB (TIGGE NEPS-G) -> one 23-member Zarr per initialisation date, with daily fields.

Output variables, all shaped (member, lead_day, latitude, longitude):
- rain24: 24 h rain in mm for forecast days 1..10 (00-00 UTC days; IMD's day ends 03 UTC — see config)
- tmax:   daily maximum 2 m temperature in deg C

Members: 0 = control, 1-11 = 00 UTC perturbed, 12-22 = previous day's 12 UTC perturbed (lagged),
re-aligned to the same valid times. This is the adapter to replace when Mithuna-ENS arrives.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

N_DAYS = 10


def _open_single_var(path: Path) -> xr.DataArray:
    ds = xr.open_dataset(path, engine="cfgrib", backend_kwargs={"indexpath": ""})
    (name,) = list(ds.data_vars)
    da = ds[name]
    if "number" not in da.dims:
        da = da.expand_dims(number=[int(da.coords.get("number", 0))])
    return da.drop_vars([c for c in ("time", "valid_time", "surface", "heightAboveGround") if c in da.coords])


def _hours(step: xr.DataArray) -> np.ndarray:
    return (step.values / np.timedelta64(1, "h")).astype(int)


def _align_lagged(da: xr.DataArray, offset_h: int, n_perturbed: int) -> xr.DataArray:
    h = _hours(da["step"]) - offset_h
    da = da.assign_coords(step=pd.to_timedelta(h, unit="h"))
    da = da.sel(step=da["step"] >= pd.Timedelta(0))
    return da.assign_coords(number=da["number"].values + n_perturbed)


def _members(paths: list[Path | None], offset_h: int) -> xr.DataArray:
    cf, pf, lag = paths
    parts = [_open_single_var(cf), _open_single_var(pf)]
    n_pert = parts[1].sizes["number"]
    if lag is not None and lag.exists():
        parts.append(_align_lagged(_open_single_var(lag), offset_h, n_pert))
    return xr.concat(parts, dim="number", join="inner").rename(number="member")


def daily_rain(tp: xr.DataArray) -> xr.DataArray:
    """tp accumulated from step 0 (metres or kg m-2) -> 24 h totals in mm for days 1..N."""
    hours = _hours(tp["step"])
    vals = []
    for d in range(1, N_DAYS + 1):
        a, b = 24 * (d - 1), 24 * d
        if a not in hours or b not in hours:
            break
        acc = tp.isel(step=int(np.where(hours == b)[0][0])) - tp.isel(step=int(np.where(hours == a)[0][0]))
        vals.append(acc)
    out = xr.concat(vals, dim="lead_day").assign_coords(lead_day=np.arange(1, len(vals) + 1))
    if tp.attrs.get("units", "") in ("m", "metres"):
        out = out * 1000.0
    return out.clip(min=0.0).rename("rain24")


def daily_tmax(mx2t6: xr.DataArray) -> xr.DataArray:
    """6-hourly max 2 m temperature (K) -> daily max in deg C for days 1..N."""
    hours = _hours(mx2t6["step"])
    vals = []
    for d in range(1, N_DAYS + 1):
        sel = (hours > 24 * (d - 1)) & (hours <= 24 * d)
        if sel.sum() < 4:
            break
        vals.append(mx2t6.isel(step=np.where(sel)[0]).max("step"))
    out = xr.concat(vals, dim="lead_day").assign_coords(lead_day=np.arange(1, len(vals) + 1))
    return (out - 273.15).rename("tmax")


def grib_to_zarr(raw_dir: Path, zarr_dir: Path, init_date: dt.date, lag_offset_h: int = 12) -> Path:
    ds_ = init_date.isoformat()
    f = lambda kind, name: raw_dir / f"{ds_}_{kind}_{name}.grib"  # noqa: E731
    tp = _members([f("00_cf", "tp"), f("00_pf", "tp"), f("lag12_pf", "tp")], lag_offset_h)
    mx = _members([f("00_cf", "mx2t6"), f("00_pf", "mx2t6"), f("lag12_pf", "mx2t6")], lag_offset_h)
    out = xr.Dataset({"rain24": daily_rain(tp), "tmax": daily_tmax(mx)})
    out = out.transpose("member", "lead_day", "latitude", "longitude")
    out = out.assign_coords(valid_date=("lead_day", pd.to_datetime([init_date + dt.timedelta(days=int(d)) for d in out.lead_day.values])))
    out.attrs.update(init_date=ds_, source="TIGGE NCMRWF NEPS-G", members=int(out.sizes["member"]))
    path = zarr_dir / f"neps-g_{ds_}.zarr"
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_zarr(path, mode="w")
    return path
