"""IMD real-time gridded rainfall (0.25°) as ground truth for the 2025 replay.

    uv run vayu obs-rain --start 2025-06-01 --end 2025-09-30

Final IMD gridded data for 2025 is not published yet (IMD Pune lists 1901-2024), so this uses IMD's
**provisional real-time** product through `imdlib` (no registration). Label every result built on it
as provisional, and re-run against the final data when IMD releases 2025.

Day convention: IMD's rainfall day ends at 08:30 IST (03 UTC). Which calendar date IMD stamps on each
24 h total (the day it ends vs the day it starts) is UNVERIFIED here — check the IMD Pune data
description before scoring forecasts one day at a time. Our forecast days are 00-00 UTC.

    uv run vayu obs-years            final IMD rain for the model-climate years (2021-2024), for the bias correction

Outputs:
- data/obs/imd_realtime/rain/*.grd                   raw daily files (one per day, ~70 KB each)
- data/obs/imd_rain_realtime_<start>_<end>.nc        Maharashtra crop, NaN where IMD has no data
- data/obs/imd_rain_talukas_<start>_<end>.csv        daily area-weighted mean and max-cell rain per taluka
"""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import xarray as xr

PROVISIONAL_NOTE = ("IMD real-time (provisional) 0.25° gridded rainfall via imdlib; not the final IMD dataset. "
                    "24 h totals ending 08:30 IST.")


def download(start: str, end: str, raw_dir: Path, var: str = "rain") -> tuple[list[pd.Timestamp], list[pd.Timestamp]]:
    """Fetch daily files one by one so that a missing day does not stop the rest. Returns (ok, missing)."""
    import imdlib

    raw_dir.mkdir(parents=True, exist_ok=True)
    ok, missing = [], []
    for day in pd.date_range(start, end, freq="D"):
        d = day.strftime("%Y-%m-%d")
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                imdlib.get_real_data(var, d, d, str(raw_dir))
            f = raw_dir / f"rain_ind0.25_{day.strftime('%y_%m_%d')}.grd"
            (ok if f.exists() and f.stat().st_size >= 1024 else missing).append(day)
        except Exception:
            missing.append(day)
    return ok, missing


FINAL_NOTE = "IMD final 0.25° gridded rainfall (yearly archive files) via imdlib. 24 h totals ending 08:30 IST."


def series_file(obs_dir: Path, year: int) -> Path | None:
    """The real-time taluka series for one year's monsoon (the longest, if there are several), or None."""
    files = list(obs_dir.glob(f"imd_rain_talukas_{year}-*.csv"))
    return max(files, key=lambda f: f.stat().st_size) if files else None


def _year_file(year: int, root: Path) -> Path:
    return root / "rain" / f"{year}.grd"


def _year_complete(year: int, root: Path) -> bool:
    """A yearly file is days × 129 × 135 float32 values; anything else is a failed or partial download."""
    f = _year_file(year, root)
    return f.exists() and f.stat().st_size == (366 if year % 4 == 0 else 365) * 129 * 135 * 4


def download_year(year: int, root: Path) -> Path:
    """Fetch IMD's final rainfall file for one year (~25 MB). A complete file on disk is not fetched again."""
    import imdlib

    f = _year_file(year, root)
    if not _year_complete(year, root):
        f.parent.mkdir(parents=True, exist_ok=True)
        imdlib.get_data("rain", year, year, fn_format="yearwise", file_dir=str(root))
        if not _year_complete(year, root):
            raise RuntimeError(f"IMD rainfall for {year}: incomplete download ({f})")
    return f


def build_years(cfg: dict[str, Any], years: list[int], obs_dir: Path, talukas) -> Path:
    """Taluka rain, May-October, from IMD's final yearly files -> imd_final_talukas_<first>_<last>.csv."""
    from concurrent.futures import ThreadPoolExecutor

    import imdlib

    root = obs_dir / "imd_yearly"
    # One redirect around all threads: redirect_stdout swaps a global, so it is not safe inside each thread.
    with contextlib.redirect_stdout(io.StringIO()), ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda y: download_year(y, root), years))
    parts = []
    for y in years:
        with contextlib.redirect_stdout(io.StringIO()):
            da = imdlib.open_data("rain", y, y, "yearwise", str(root)).get_xarray()["rain"]
        da = crop(da.rename(lat="latitude", lon="longitude"), cfg["area"]["nanded"] | {
            "south": cfg["area"]["nanded"]["south"] - 0.5, "north": cfg["area"]["nanded"]["north"] + 0.5,
            "west": cfg["area"]["nanded"]["west"] - 0.5, "east": cfg["area"]["nanded"]["east"] + 0.5})
        parts.append(taluka_series(da.where(da >= 0).sel(time=slice(f"{y}-05-01", f"{y}-10-31")), talukas))
    out = obs_dir / f"imd_final_talukas_{min(years)}_{max(years)}.csv"
    pd.concat(parts, ignore_index=True).to_csv(out, index=False)
    return out


def open_days(days: list[pd.Timestamp], raw_dir: Path, var: str = "rain") -> xr.DataArray:
    import imdlib

    parts = []
    for day in days:
        d = day.strftime("%Y-%m-%d")
        with contextlib.redirect_stdout(io.StringIO()):
            parts.append(imdlib.open_real_data(var, d, d, str(raw_dir)).get_xarray()[var])
    da = xr.concat(parts, dim="time").rename(lat="latitude", lon="longitude")
    return da.where(da >= 0)  # IMD uses negative fill values for no data


def crop(da: xr.DataArray, area: dict[str, float]) -> xr.DataArray:
    return da.sel(latitude=slice(area["south"], area["north"]), longitude=slice(area["west"], area["east"]))


def build(cfg: dict[str, Any], start: str, end: str, obs_dir: Path) -> dict[str, Any]:
    raw = obs_dir / "imd_realtime" / "rain"
    ok, missing = download(start, end, raw)
    if not ok:
        raise RuntimeError(f"No IMD real-time rainfall could be downloaded for {start}..{end}")
    da = crop(open_days(ok, raw), cfg["area"]["maharashtra"])
    full = pd.date_range(start, end, freq="D")
    da = da.reindex(time=full)  # missing days become NaN, not silently dropped
    ds = da.to_dataset(name="rain")
    ds["rain"].attrs.update(units="mm/day", long_name="24 h rainfall")
    ds.attrs.update(note=PROVISIONAL_NOTE, missing_days=",".join(d.strftime("%Y-%m-%d") for d in missing))
    nc = obs_dir / f"imd_rain_realtime_{start}_{end}.nc"
    ds.to_netcdf(nc)
    return {"netcdf": nc, "days_ok": len(ok), "days_missing": [d.strftime("%Y-%m-%d") for d in missing], "rain": ds["rain"]}


def taluka_series(rain: xr.DataArray, talukas) -> pd.DataFrame:
    """Daily rain per taluka: area-weighted mean over overlapping cells, and the wettest overlapping cell."""
    from vayu.alert.aggregate import area_weights

    lon, lat = rain["longitude"].values, rain["latitude"].values
    w = area_weights(talukas, lon, lat)               # (unit, lat, lon), rows sum to 1
    vals = rain.values                                 # (time, lat, lon)
    rows = []
    for u, name in enumerate(talukas["name"]):
        wu = w[u]
        cells = wu > 0
        for t, day in enumerate(pd.to_datetime(rain["time"].values)):
            v = vals[t]
            good = cells & ~np.isnan(v)
            mean = float((wu[good] * v[good]).sum() / wu[good].sum()) if good.any() else np.nan
            mx = float(np.nanmax(v[cells])) if good.any() else np.nan
            rows.append({"date": day.date().isoformat(), "taluka": name, "mean_mm": round(mean, 1),
                         "max_cell_mm": round(mx, 1), "n_cells": int(cells.sum())})
    return pd.DataFrame(rows)
