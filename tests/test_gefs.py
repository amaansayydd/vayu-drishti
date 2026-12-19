"""Offline test of the GEFS rate -> daily conversion (no network)."""

import numpy as np
import pandas as pd
import pytest
import xarray as xr

from vayu.ingest.gefs import to_daily


def _fake(n_members=3):
    # Like dynamical.org GEFS: 3-hourly to 240 h then 6-hourly; step 0 is NaN; latitude descending.
    lead_h = np.r_[np.arange(0, 241, 3), np.arange(246, 265, 6)]
    lat, lon = np.array([19.0, 18.75]), np.array([77.0, 77.25])
    shape = (n_members, lead_h.size, lat.size, lon.size)
    rate = np.full(shape, 1.0 / 3600.0)              # 1 mm/h everywhere
    rate[:, 0] = np.nan
    rate[1] *= 2                                      # member 1: 2 mm/h
    tmax = np.broadcast_to((20 + (lead_h % 24) / 3.0)[None, :, None, None], shape).copy()
    tmax[:, 0] = np.nan
    coords = {"ensemble_member": np.arange(n_members), "lead_time": pd.to_timedelta(lead_h, unit="h"),
              "latitude": lat, "longitude": lon}
    dims = ("ensemble_member", "lead_time", "latitude", "longitude")
    return xr.Dataset({"precipitation_surface": (dims, rate), "maximum_temperature_2m": (dims, tmax)}, coords=coords)


def test_daily_rain_and_tmax_from_gefs_rates():
    out = to_daily(_fake())
    assert dict(out.sizes) == {"member": 3, "lead_day": 10, "latitude": 2, "longitude": 2}
    assert np.allclose(out.rain24.sel(member=0).values, 24.0)    # 1 mm/h x 24 h, every day incl. day 10
    assert np.allclose(out.rain24.sel(member=1).values, 48.0)
    assert np.allclose(out.tmax.values, 20 + 21 / 3.0)            # largest step value in (24(d-1), 24d]
    assert out.latitude.values.tolist() == [18.75, 19.0]          # sorted ascending like the rest


def test_daily_stops_when_leads_run_out():
    out = to_daily(_fake().sel(lead_time=slice(None, pd.Timedelta(hours=100))))
    assert out.sizes["lead_day"] == 4


def test_download_many_retries_skips_and_reports(monkeypatch, tmp_path):
    import datetime as dt

    import vayu.ingest.gefs as g

    calls = {}

    def fake(cfg, d, zarr_dir):
        calls[d] = calls.get(d, 0) + 1
        if d.day == 1 and calls[d] < 3:
            raise OSError("Can't assign requested address")   # network drop, recovers on attempt 3
        if d.day == 2:
            raise KeyError("GEFS has no 00 UTC run")              # missing date: no retries
        if d.day == 3:
            raise OSError("down for good")
        return tmp_path / f"{d}.zarr"

    monkeypatch.setattr(g, "gefs_to_zarr", fake)
    monkeypatch.setattr(g.time, "sleep", lambda s: None)
    days = [dt.date(2022, 8, k) for k in (1, 2, 3, 4)]
    failed = g.download_many({}, days, tmp_path, retries=4, log=lambda m: None)
    assert failed == [days[1], days[2]]
    assert calls == {days[0]: 3, days[1]: 1, days[2]: 4, days[3]: 1}
