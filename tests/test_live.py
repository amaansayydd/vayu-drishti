"""Live mode without the network: a fake store stands in for dynamical.org."""

import datetime as dt

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import xarray as xr
from shapely.geometry import box

from vayu.config import load_config
from vayu.live import IST, NoCompleteRun, day_window, first_full_day, load_saved, newest_complete_run, proposals, save

CFG = load_config()
AREA = {"north": 19.5, "south": 18.5, "west": 77.0, "east": 78.0}
TALUKAS = gpd.GeoDataFrame({"name": ["Loha", "Kinwat"], "name_mr": ["लोहा", "किनवट"]},
                           geometry=[box(77.0, 18.5, 77.5, 19.5), box(77.6, 18.5, 78.0, 19.5)], crs=4326)


def _store(inits, mm_per_day=24.0, n_members=31):
    lead_h = np.arange(0, 265, 3)
    lat, lon = np.arange(19.5, 18.4, -0.25), np.arange(77.0, 78.1, 0.25)
    shape = (len(inits), n_members, lead_h.size, lat.size, lon.size)
    rate = np.full(shape, mm_per_day / 86400.0)
    rate[:, :, 0] = np.nan
    dims = ("init_time", "ensemble_member", "lead_time", "latitude", "longitude")
    return xr.Dataset({"precipitation_surface": (dims, rate), "maximum_temperature_2m": (dims, np.full(shape, 30.0))},
                      coords={"init_time": pd.to_datetime(inits), "ensemble_member": np.arange(n_members),
                              "lead_time": pd.to_timedelta(lead_h, unit="h"), "latitude": lat, "longitude": lon})


def test_half_uploaded_run_is_skipped_for_the_one_before():
    ds = _store(["2027-07-01", "2027-07-02"])
    assert newest_complete_run(ds, AREA, 25)[0] == dt.date(2027, 7, 2)
    ds["precipitation_surface"][1, :, 40:] = np.nan                      # later hours not uploaded yet
    init, daily = newest_complete_run(ds, AREA, 25)
    assert init == dt.date(2027, 7, 1) and daily.sizes["member"] == 31


def test_a_few_missing_members_are_dropped_and_too_many_refused():
    ds = _store(["2027-07-02"])
    ds["precipitation_surface"][0, :3, 10] = np.nan
    assert newest_complete_run(ds, AREA, 25)[1].sizes["member"] == 28
    ds["precipitation_surface"][0, :10, 10] = np.nan
    with pytest.raises(NoCompleteRun):
        newest_complete_run(ds, AREA, 25)


def _rows(init, mm):
    day, daily = newest_complete_run(_store([init], mm), AREA, 25)
    return proposals(CFG, day, daily, TALUKAS)


def test_monsoon_run_quotes_the_success_rate_and_has_no_efi():
    _, rows = _rows("2027-07-02", 36.0)
    day1 = rows[(rows["lead_day"] == 1) & (rows["unit"] == "Loha")].iloc[0]
    assert day1["colour"] == "yellow" and day1["came_true"] == CFG["colour_rules"]["rain_mean"]["yellow"]["came_true"][0] and day1["valid_date"] == "2027-07-02"
    assert "about 3 in 10" in day1["reason_en"] and "EFI" not in day1["reason_en"] + day1["reason_mr"]
    assert rows["efi"].isna().all() and rows["colour_efi"].isna().all()
    assert set(rows.loc[rows["lead_day"] == 2, "colour"]) == {"orange"}       # 36 mm is above day 2's 33 mm


def test_run_outside_the_monsoon_says_the_cutoff_is_untested():
    _, rows = _rows("2026-12-31", 36.0)
    r = rows.iloc[0]
    assert r["colour"] == "yellow" and pd.isna(r["came_true"])
    assert "untested" in r["reason_en"] and "in 10" not in r["reason_en"] and "तपासलेली नाही" in r["reason_mr"]
    # The month the run STARTS decides: a 29 September run keeps its track record into October.
    _, late = _rows("2027-09-29", 36.0)
    assert late["came_true"].notna().all()


def test_first_full_day():
    init = dt.date(2026, 12, 31)
    assert day_window(init, 1)[0] == dt.datetime(2026, 12, 31, 5, 30, tzinfo=IST)
    assert first_full_day(init, dt.datetime(2026, 12, 31, 12, 15, tzinfo=IST)) == 2     # when the run is published
    assert first_full_day(init, dt.datetime(2027, 1, 1, 5, 31, tzinfo=IST)) == 3
    assert first_full_day(init, dt.datetime(2027, 3, 1, tzinfo=IST)) == 10


def test_save_and_reload(tmp_path):
    assert load_saved(tmp_path) is None
    fields, rows = _rows("2026-12-31", 36.0)
    save(fields, rows, tmp_path)
    f, r = load_saved(tmp_path)
    assert f.attrs["init_date"] == "2026-12-31" and np.allclose(f["ens_mean"], fields["ens_mean"])
    assert r["reason_mr"].tolist() == rows["reason_mr"].tolist() and r["colour"].tolist() == rows["colour"].tolist()
