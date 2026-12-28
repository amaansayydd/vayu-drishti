import numpy as np
import pandas as pd
import pytest

from vayu.verify.corrected_mm import (auc, bootstrap_auc_difference, corrected_probability, equivalent_raw_mm,
                                      fit_equivalents, matching_cutoff, near_heavy, window_equivalents)


def test_equivalent_undoes_a_dry_bias():
    rng = np.random.default_rng(0)
    obs = rng.gamma(0.5, 40, 20000)
    raw = rng.gamma(0.5, 40, (2000, 31)) * 0.4            # same climate, 60 % too dry
    assert equivalent_raw_mm(raw, obs, 64.5) == pytest.approx(64.5 * 0.4, rel=0.05)


def test_no_observed_heavy_rain_means_no_warning():
    assert equivalent_raw_mm(np.ones(50), np.zeros(50), 64.5) == float("inf")


def test_fit_is_per_lead_and_uses_only_forecast_dates():
    rain = pd.DataFrame({"lead_day": [1, 2], "valid_date": ["2025-08-01"] * 2, "unit": ["A"] * 2,
                         "members": [np.arange(10.0), np.arange(10.0) * 2]})
    imd = pd.DataFrame({"date": ["2025-08-01", "2025-08-01", "2025-09-01"], "taluka": ["A", "B", "A"],
                        "mean_mm": [100.0, 0.0, 100.0]})   # September must not count: share stays 1/2
    eq = fit_equivalents(rain, imd, 64.5)
    assert eq == {1: pytest.approx(4.5), 2: pytest.approx(9.0)}
    assert corrected_probability(rain, eq).tolist() == [0.5, 0.5]


def test_matching_cutoff_prefers_stricter_on_ties():
    p = np.array([1.0, 0.75, 0.25, 0.25])
    assert matching_cutoff(p, 2, 4) == 0.75                # 2/4 and 3/4 both give 2 warnings
    assert matching_cutoff(p, 4, 4) == 0.25


def test_auc():
    e = np.array([False, False, True, True])
    assert auc([1, 2, 3, 4], e) == 1.0
    assert auc([0, 0, 0, 0], e) == 0.5
    assert np.isnan(auc([1, 2], np.array([False, False])))


def test_near_heavy_window():
    imd = pd.DataFrame({"date": ["2025-07-10"], "taluka": ["A"], "mean_mm": [64.5]})
    df = pd.DataFrame({"unit": ["A", "A", "B"], "valid_date": ["2025-07-11", "2025-07-12", "2025-07-10"]})
    assert near_heavy(df, imd, 64.5).tolist() == [True, False, False]


def test_bootstrap_identical_scores_have_no_difference():
    days = pd.date_range("2025-06-01", periods=30).strftime("%Y-%m-%d")
    df = pd.DataFrame({"valid_date": days, "block_group": "x", "a": np.arange(30.0), "e": np.arange(30) % 7 == 0})
    assert bootstrap_auc_difference(df.assign(b=df.a), "a", "b", "e", n=50) == (0.0, 0.0, 0.0)


def test_window_fit_uses_only_nearby_days_of_the_climate_years():
    clim = pd.DataFrame([{"init_date": d, "valid_date": d, "lead_day": 1, "unit": "A", "members": np.full(4, mm)}
                         for d, mm in (("2023-06-20", 10.0), ("2024-06-25", 30.0), ("2024-09-01", 500.0))])
    imd = pd.DataFrame({"date": ["2023-06-20", "2024-06-25", "2024-09-01"], "taluka": "A", "mean_mm": [0.0, 80.0, 80.0]})
    rain = pd.DataFrame({"init_date": ["2025-06-22", "2025-08-28"], "lead_day": [1, 1],
                         "members": [np.array([20.0, 40.0]), np.array([400.0, 600.0])]})
    eq = window_equivalents(rain, clim, imd, {"years": [2023, 2024], "half_window_days": 15}, 64.5)
    assert eq.tolist() == [20.0, 500.0]                      # June never sees September's 500 mm, nor the reverse
    assert corrected_probability(rain, eq).tolist() == [1.0, 0.5]


def test_yearly_imd_file_is_checked_for_size(tmp_path):
    from vayu.verify.imd_obs import _year_complete

    (tmp_path / "rain").mkdir()
    (tmp_path / "rain" / "2024.grd").write_bytes(b"error page")
    assert not _year_complete(2024, tmp_path) and not _year_complete(2023, tmp_path)
