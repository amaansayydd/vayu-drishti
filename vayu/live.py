"""Live mode: the newest GEFS run -> forecast rain and colour proposals for the next 10 days.

    uv run vayu live

Same colour rule and code path as the replays (vayu.pipeline.propose_rain), with three differences:
- The store is reopened on every fetch: an open session is a frozen snapshot and would never show new runs.
- A run is used only when it is complete (all 10 days, at least `live.min_members` members); otherwise the run before it.
- No EFI: its climate (~124 past runs for the date) is too much to fetch on demand. The EFI does not set the colours.

Timing: dynamical.org publishes the 00 UTC run at about 06:45 UTC (12:15 IST; seen on 31 Dec 2026), when forecast day 1
(05:30 IST to 05:30 IST) is already ~7 hours old. The first FULL day still ahead is therefore usually day 2, and day 2's
success rates are the ones that describe it (docs/live_mode.md).
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import xarray as xr

from vayu.alert.aggregate import unit_masks_3d, unit_stat
from vayu.ingest.gefs import ATTRIBUTION, N_DAYS, open_fresh, read_init, to_daily
from vayu.pipeline import propose_rain
from vayu.replay import rain_day

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


class NoCompleteRun(RuntimeError):
    pass


def day_window(init: dt.date, lead_day: int) -> tuple[dt.datetime, dt.datetime]:
    """Start and end (IST) of a forecast day's 24 h."""
    start = dt.datetime.combine(rain_day(init, lead_day), dt.time(0), dt.timezone.utc).astimezone(IST)
    return start, start + dt.timedelta(days=1)


def first_full_day(init: dt.date, now: dt.datetime, n_days: int = N_DAYS) -> int:
    """First forecast day that has not started yet (the last day if the run is too old)."""
    return next((d for d in range(1, n_days + 1) if day_window(init, d)[0] >= now), n_days)


def complete_members(daily: xr.Dataset) -> xr.Dataset:
    """Only members with rain on every day and cell. A run still being uploaded has gaps (NaN)."""
    ok = daily["rain24"].notnull().all(("lead_day", "latitude", "longitude"))
    return daily.isel(member=np.flatnonzero(ok.values))


def newest_complete_run(ds: xr.Dataset, area: dict[str, float], min_members: int, tries: int = 3) -> tuple[dt.date, xr.Dataset]:
    for t in sorted(ds["init_time"].values, reverse=True)[:tries]:
        init = pd.Timestamp(t).date()
        daily = to_daily(read_init(ds, init, area))
        if daily.sizes["lead_day"] == N_DAYS:
            daily = complete_members(daily)
            if daily.sizes["member"] >= min_members:
                return init, daily
    raise NoCompleteRun(f"none of the {tries} newest GEFS runs is complete yet")


def proposals(cfg: dict[str, Any], init: dt.date, daily: xr.Dataset, talukas) -> tuple[xr.Dataset, pd.DataFrame]:
    """Ensemble-mean fields and one row per forecast day × taluka."""
    lat, lon = daily["latitude"].values, daily["longitude"].values
    mask = unit_masks_3d(talukas, lon, lat)
    names = list(talukas["name"])
    names_mr = list(talukas["name_mr"]) if "name_mr" in talukas else [None] * len(names)
    rows, means = [], []
    for li, d in enumerate(daily["lead_day"].values):
        rain = daily["rain24"].isel(lead_day=li).values
        _, props = propose_rain(rain, None, mask, names, names_mr, cfg, rain_day(init, int(d)).isoformat(), int(d), "gefs")
        mean = rain.astype(float).mean(axis=0)
        for r, mm in zip(props, unit_stat(mean, mask, len(names), "mean")):
            r.update(init_date=init.isoformat(), ens_mean_mm=round(float(mm), 3))
        rows.extend(props)
        means.append(mean)
    fields = xr.Dataset({"ens_mean": (("lead_day", "latitude", "longitude"), np.stack(means).astype(np.float32))},
                        coords={"lead_day": daily["lead_day"].values, "latitude": lat, "longitude": lon})
    fields.attrs.update(init_date=init.isoformat(), members=int(daily.sizes["member"]), licence=ATTRIBUTION)
    return fields, pd.DataFrame(rows)


def fetch(cfg: dict[str, Any], talukas) -> tuple[xr.Dataset, pd.DataFrame]:
    """Download the newest complete run (Nanded plus a margin, 15-30 s) and propose colours."""
    b = cfg["area"]["nanded"]
    area = {"north": b["north"] + 0.5, "south": b["south"] - 0.5, "west": b["west"] - 0.5, "east": b["east"] + 0.5}
    init, daily = newest_complete_run(open_fresh(cfg["gefs"]["store_url"]), area, cfg["live"]["min_members"])
    fields, rows = proposals(cfg, init, daily, talukas)
    fields.attrs["fetched_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    return fields, rows


def save(fields: xr.Dataset, rows: pd.DataFrame, out_root: Path) -> Path:
    """Keep each live run, so it can be scored against IMD later and shown when there is no internet."""
    out = out_root / "live" / fields.attrs["init_date"]
    out.mkdir(parents=True, exist_ok=True)
    fields.to_netcdf(out / "fields.nc")
    # JSON keeps None and text exactly; written last, so a folder with rows.json is a finished one.
    (out / "rows.json").write_text(json.dumps(rows.to_dict("records"), ensure_ascii=False, default=_plain))
    return out


def load_saved(out_root: Path) -> tuple[xr.Dataset, pd.DataFrame] | None:
    """The newest saved live run, or None."""
    done = sorted((out_root / "live").glob("*/rows.json"))
    if not done:
        return None
    with xr.open_dataset(done[-1].parent / "fields.nc") as ds:
        return ds.load(), pd.DataFrame(json.loads(done[-1].read_text()))


def _plain(x):
    if isinstance(x, np.generic):
        return x.item()
    raise TypeError(type(x))
