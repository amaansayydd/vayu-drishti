import datetime as dt

import numpy as np
import pandas as pd

from vayu.alert.imd import propose_colour_efi
from vayu.alert.reasons import Proposal, reason
from vayu.detect.efi import climate_quantiles, efi
from vayu.replay import rain_day, verify

RULES = {"red": {"min_efi": 0.9, "min_sot": 0.0}, "orange": {"min_efi": 0.75}, "yellow": {"min_efi": 0.6}}


def test_efi_dry_forecast_is_not_wet_when_climate_has_many_zeros():
    rng = np.random.default_rng(1)
    clim = np.where(rng.random((4000, 1)) < 0.4, 0.0, rng.gamma(1.0, 10.0, (4000, 1)))
    q = climate_quantiles(clim)
    assert efi(np.zeros((31, 1)), q)[0] < -0.3          # all-dry forecast is drier than normal
    assert abs(efi(clim[:3000:97], q)[0]) < 0.25         # climate-like forecast is near zero


def test_efi_colour_rules():
    assert propose_colour_efi(0.5, 1.0, RULES) == "green"
    assert propose_colour_efi(0.65, -1.0, RULES) == "yellow"
    assert propose_colour_efi(0.8, -1.0, RULES) == "orange"
    assert propose_colour_efi(0.95, -0.2, RULES) == "orange"   # red needs SOT >= 0
    assert propose_colour_efi(0.95, 0.1, RULES) == "red"
    assert propose_colour_efi(float("nan"), 1.0, RULES) == "green"


def test_rain_day_is_start_of_24h():
    assert rain_day(dt.date(2025, 8, 14), 1) == dt.date(2025, 8, 14)
    assert rain_day(dt.date(2025, 8, 14), 3) == dt.date(2025, 8, 16)


def test_unusual_reason_both_languages():
    p = Proposal("Loha", "लोहा", "yellow", "unusual", 19, 31, "2025-08-28", 1, efi=0.71)
    assert "90th percentile" in reason(p, "en") and "0.71" in reason(p, "en")
    assert "लोहा" in reason(p, "mr")


def test_verify_tolerance_window():
    replay = pd.DataFrame({"unit": ["A", "A", "B"], "valid_date": ["2025-08-14", "2025-08-20", "2025-08-14"],
                           "lead_day": [1, 1, 1], "colour": ["yellow", "yellow", "green"], "p_heavy": [0, 0, 0]})
    imd = pd.DataFrame({"date": ["2025-08-15", "2025-08-14"], "taluka": ["A", "B"], "mean_mm": [100.0, 80.0]})
    v = verify(replay, imd).iloc[0]
    assert v["flags"] == 2 and v["flags_near_heavy_rain"] == 1            # A on 14th hits IMD 15th; A on 20th is false
    assert v["heavy_taluka_days"] == 2 and v["detected"] == 1              # B missed
    v0 = verify(replay, imd, tolerance_days=0).iloc[0]
    assert v0["detected"] == 0


def test_district_summary_wide_and_named():
    from vayu.alert.district import district_summary

    def row(u, c):
        return {"unit": u, "unit_mr": u + "-mr", "colour": c, "valid_date": "2025-09-26"}

    wide = district_summary([row("A", "orange"), row("B", "yellow"), row("C", "green")], "Nanded", "नांदेड")
    assert wide["colour"] == "orange" and wide["wide"] and wide["n_flagged"] == 2
    assert "cannot pinpoint" in wide["text_en"] and "नांदेड" in wide["text_mr"]
    few = district_summary([row("A", "yellow"), row("B", "green"), row("C", "green")], "Nanded", "नांदेड")
    assert not few["wide"] and "in A." in few["text_en"] and "A-mr" in few["text_mr"]
    none = district_summary([row("A", "green")], "Nanded", "नांदेड")
    assert none["colour"] == "green" and "no warning" in none["text_en"]


def test_verify_district_counts_any_taluka():
    import pandas as pd

    from vayu.replay import verify_district

    rep = pd.DataFrame({"unit": ["A", "B", "A", "B"], "lead_day": 1,
                        "valid_date": ["2025-09-26", "2025-09-26", "2025-09-20", "2025-09-20"],
                        "colour": ["orange", "green", "yellow", "green"]})
    imd = pd.DataFrame({"date": ["2025-09-27", "2025-09-10"], "taluka": ["B", "A"], "mean_mm": [80.0, 70.0]})
    v = verify_district(rep, imd).iloc[0]
    assert (v["hits"], v["false_alarms"], v["misses"]) == (1, 1, 0)   # 26 Sep verified via B on 27 Sep
