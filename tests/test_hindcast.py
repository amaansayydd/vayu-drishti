import datetime as dt

import numpy as np
import pandas as pd
import pytest

from vayu.climate.model_climate import climate_dates
from vayu.verify.hindcast import block_difference, csi, equal_warning_flags, held_out_probability
from vayu.verify.corrected_mm import auc


def test_a_scored_year_never_enters_its_own_climate():
    days = climate_dates(dt.date(2022, 7, 10), [2021, 2022, 2023, 2024], 15)
    assert {d.year for d in days} == {2021, 2023, 2024} and len(days) == 93


def test_correction_is_fitted_on_the_other_years_only():
    rows = [{"init_date": f"{y}-07-0{k}", "valid_date": f"{y}-07-0{k}", "lead_day": 1, "unit": "A",
             "members": np.full(4, mm)} for y, mm in ((2021, 10.0), (2022, 50.0)) for k in (1, 2)]
    imd = pd.DataFrame({"date": [r["valid_date"] for r in rows], "taluka": "A", "mean_mm": [80.0, 0.0, 80.0, 0.0]})
    p = held_out_probability(pd.DataFrame(rows), imd, 64.5)
    # 2021's threshold comes from 2022 (50 mm) so its 10 mm never passes; 2022's from 2021 (10 mm) so it always does.
    assert p.tolist() == [0.0, 0.0, 1.0, 1.0]


def test_equal_warning_cutoffs_ignore_the_scored_year():
    d1 = pd.DataFrame({"year": ["a"] * 4 + ["b"] * 4, "EFI": [1, 0, 0, 0, 1, 1, 0, 0], "members_total": 4,
                       "ens_mean_mm": [40.0, 30, 20, 10, 9, 8, 7, 6], "p_corrected": [1.0, 0.75, 0.5, 0, 0.5, 0.25, 0, 0]})
    f = equal_warning_flags(d1.assign(EFI=d1.EFI.astype(bool)))
    assert f["plain mean rain"].tolist() == [True] * 4 + [False] * 4      # a uses b's cut (8 mm); b uses a's (40 mm)
    assert f["corrected mm"].tolist() == [True, True, True, False] + [False] * 4


def test_csi_and_block_difference():
    assert csi([1, 1, 0, 0], [1, 0, 1, 0]) == pytest.approx(1 / 3)
    days = pd.date_range("2021-06-01", periods=40).strftime("%Y-%m-%d")
    near = np.arange(40) % 6 == 0
    df = pd.DataFrame({"valid_date": days, "year": "2021", "near": near, "good": near * 1.0, "bad": near * -1.0})
    d, lo, hi = block_difference(df, "good", "bad", auc, n=100)
    assert (d, lo, hi) == (1.0, 1.0, 1.0)
    assert block_difference(df, "good", "good", auc, n=20) == (0.0, 0.0, 0.0)
