import datetime as dt

import numpy as np
import xarray as xr

from tests.grib_fixtures import make_case
from vayu.ingest.grib import grib_to_zarr


def test_grib_to_zarr_members_and_daily_fields(tmp_path):
    make_case(tmp_path / "raw")
    ds = xr.open_zarr(grib_to_zarr(tmp_path / "raw", tmp_path / "zarr", dt.date(2025, 8, 28)))
    assert dict(ds.sizes) == {"member": 23, "lead_day": 10, "latitude": 4, "longitude": 5}
    rain = ds.rain24.isel(latitude=0, longitude=0).values
    assert np.allclose(rain[0], 24.0, atol=1e-3)                 # control: 1 mm/h
    assert np.allclose(rain[1], rain[12], atol=1e-3)             # lagged member 1 aligned to 00 UTC valid times
    assert np.allclose(ds.tmax.isel(member=0).values, 29.85, atol=1e-3)
    assert str(ds.valid_date.values[0])[:10] == "2025-08-29"
