import datetime as dt

import numpy as np
import xarray as xr

from tests.grib_fixtures import make_case
from vayu.ingest.grib import grib_to_zarr, inspect


def test_grib_to_zarr_members_lagged_and_day10(tmp_path):
    make_case(tmp_path / "raw")
    ds = xr.open_zarr(grib_to_zarr(tmp_path / "raw", tmp_path / "zarr", dt.date(2025, 9, 19)))
    assert dict(ds.sizes) == {"member": 23, "lead_day": 10, "latitude": 4, "longitude": 5}
    rain = ds.rain24.isel(latitude=0, longitude=0).values
    assert np.allclose(rain[0, :9], 24.0, atol=1e-3)            # control: 1 mm/h
    assert np.allclose(rain[1, :9], rain[12, :9], atol=1e-3)    # lagged member 1 aligned to 00 UTC valid times
    # NCMRWF stops at +240 h: lagged members (12-22) cannot cover day 10.
    assert np.isnan(rain[12:, 9]).all() and not np.isnan(rain[:12, 9]).any()
    assert ds.members_available.values.tolist() == [23] * 9 + [12]
    assert np.allclose(ds.tmax.isel(member=0).values, 29.85, atol=1e-3)
    assert np.isnan(ds.tmax.isel(member=12, lead_day=9).values).all()
    assert str(ds.valid_date.values[0])[:10] == "2025-09-20"


def test_picks_the_right_run_from_monthly_file(tmp_path):
    make_case(tmp_path / "raw")
    a = xr.open_zarr(grib_to_zarr(tmp_path / "raw", tmp_path / "zarr", dt.date(2025, 9, 20)))
    assert a.attrs["init_date"] == "2025-09-20" and a.sizes["member"] == 23


def test_inspect(tmp_path):
    make_case(tmp_path / "raw")
    out = inspect(tmp_path / "raw" / "ncmrwf" / "00" / "tp" / "2025-09_d19-19_pf.grib")
    assert "members: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]" in out and "base times: 1" in out
