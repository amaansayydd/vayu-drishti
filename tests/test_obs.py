"""Offline tests for observation aggregation (no IMD download)."""

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import xarray as xr
from shapely.geometry import box

from vayu.alert.aggregate import area_weights
from vayu.verify.imd_obs import taluka_series

LON = np.array([77.0, 77.25, 77.5])
LAT = np.array([19.0, 19.25])


def _units():
    # A: exactly the cell at (19.0, 77.0); B: straddles the two cells at lat 19.25 (one quarter / three quarters).
    a = box(76.875, 18.875, 77.125, 19.125)
    b = box(77.0625, 19.125, 77.3125, 19.375)
    return gpd.GeoDataFrame({"name": ["A", "B"]}, geometry=[a, b], crs="EPSG:4326")


def test_area_weights_sum_to_one_and_follow_overlap():
    w = area_weights(_units(), LON, LAT)
    assert w.shape == (2, 2, 3)
    assert np.allclose(w.sum(axis=(1, 2)), 1.0)
    assert w[0, 0, 0] == pytest.approx(1.0)
    assert w[1, 1, 0] == pytest.approx(0.25) and w[1, 1, 1] == pytest.approx(0.75)


def test_taluka_series_weighted_mean_max_and_missing():
    rain = np.zeros((2, 2, 3))
    rain[0, 1, 0], rain[0, 1, 1] = 100.0, 20.0     # day 1: B = 0.25*100 + 0.75*20 = 40
    rain[1] = np.nan                                 # day 2: IMD missing -> NaN, not zero
    da = xr.DataArray(rain, dims=("time", "latitude", "longitude"),
                      coords={"time": pd.date_range("2025-08-29", periods=2), "latitude": LAT, "longitude": LON})
    df = taluka_series(da, _units()).set_index(["taluka", "date"])
    assert df.loc[("B", "2025-08-29"), "mean_mm"] == pytest.approx(40.0)
    assert df.loc[("B", "2025-08-29"), "max_cell_mm"] == pytest.approx(100.0)
    assert df.loc[("A", "2025-08-29"), "mean_mm"] == 0.0
    assert np.isnan(df.loc[("B", "2025-08-30"), "mean_mm"])
