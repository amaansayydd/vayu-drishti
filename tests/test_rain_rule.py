import datetime as dt
import xml.etree.ElementTree as ET

import numpy as np
import pandas as pd
import pytest

from vayu.alert.cap import build_alert
from vayu.alert.imd import propose_colour_rain
from vayu.alert.reasons import Proposal, reason
from vayu.config import load_config
from vayu.pipeline import propose_rain
from vayu.verify.rain_rule import csi, orange_cutoff, yellow_cutoff

CFG = load_config()
RULES = {"yellow": {"min_mm": [30, 20], "later_days": True, "came_true": [0.4, 0.3, 0.2]},
         "orange": {"min_mm": [40, 30], "later_days": False, "came_true": [0.5, 0.6]}}


def _propose(mm, source="gefs", clim_mm=10.0, lead=1):
    """One unit of four cells; 31 members spread ±20 % around `mm`; climate from 0 to 2 × clim_mm."""
    rain = np.linspace(0.8, 1.2, 31)[:, None, None] * mm * np.ones((31, 2, 2))
    clim = np.linspace(0, 2 * clim_mm, 100)[:, None, None] * np.ones((100, 2, 2))
    return propose_rain(rain, clim, np.zeros((2, 2)), ["Loha"], ["लोहा"], CFG, "2025-08-28", lead, source)[1][0]


def test_cutoffs_by_forecast_day():
    assert propose_colour_rain(29.9, 1, RULES) == ("green", None, None)
    assert propose_colour_rain(30.0, 1, RULES) == ("yellow", 30.0, 0.4)
    assert propose_colour_rain(40.0, 1, RULES) == ("orange", 40.0, 0.5)
    assert propose_colour_rain(25.0, 2, RULES)[0] == "yellow"
    assert propose_colour_rain(99.0, 3, RULES) == ("yellow", 20.0, 0.2)      # orange stops after its last day
    assert propose_colour_rain(99.0, 9, RULES) == ("yellow", 20.0, None)
    assert propose_colour_rain(float("nan"), 1, RULES)[0] == "green"


def test_config_rule_is_ordered_and_never_red():
    r = CFG["colour_rules"]["rain_mean"]
    assert "red" not in r and len(r["yellow"]["came_true"]) == 10
    assert all(o > y for o, y in zip(r["orange"]["min_mm"], r["yellow"]["min_mm"]))
    assert len(r["orange"]["came_true"]) == len(r["orange"]["min_mm"])


def test_amount_sets_the_colour_and_efi_is_only_shown():
    wet_season = _propose(36, clim_mm=36)        # heavy but normal for the season: the July case the EFI missed
    assert wet_season["colour"] == "yellow" and wet_season["colour_efi"] == "green"
    assert "Not unusual" in wet_season["reason_en"] and "36 mm" in wet_season["reason_en"]
    dry_season = _propose(12, clim_mm=2)         # very unusual but not much rain: no longer a warning
    assert dry_season["colour"] == "green" and dry_season["colour_efi"] != "green"


def test_other_models_keep_the_efi_rule():
    r = _propose(12, source="ncmrwf", clim_mm=2)
    assert r["colour"] == r["colour_efi"] != "green" and r["category"] == "unusual" and r["rain_mm"] is None


def test_member_count_and_fixed_threshold_still_win():
    r = _propose(32)                             # members 25.6-38.4 mm, evenly spread: about half reach 32 mm
    assert r["members_hit"] == 16 and r["cutoff_mm"] == 32
    big = _propose(150)
    assert big["colour"] == "orange" and big["category"] == "very_heavy" and big["rain_mm"] is None


def test_reason_and_cap_quote_the_success_rate_not_member_agreement():
    p = Proposal("Loha", "लोहा", "yellow", "heavy", 30, 31, "2025-08-28", 1, efi=0.71, rain_mm=38.2, cutoff_mm=32, came_true=0.34)
    en, mr = reason(p, "en"), reason(p, "mr")
    assert "30 of 31" in en and "about 3 in 10" in en and "Unusual for" in en
    assert "लोहा" in mr and "10 पैकी सुमारे 3" in mr and "असामान्य (EFI 0.71)" in mr
    xml = build_alert(p, "x@y.invalid", dt.datetime.now(dt.timezone.utc))
    ns = {"c": "urn:oasis:names:tc:emergency:cap:1.2"}
    root = ET.fromstring(xml)
    assert root.find(".//c:certainty", ns).text == "Possible"         # not "Likely", though 30 of 31 members agree
    names = {e.text for e in root.findall(".//c:valueName", ns)}
    assert "CAME_TRUE_SHARE_2021_2026" in names and "MEMBER_PROBABILITY" not in names


def test_choosing_cutoffs():
    assert csi(np.array([10, 5, 8, 4])) == pytest.approx(5 / 14)
    table = {(y, c): np.array([10, 5, 8, 4]) for y in "ab" for c in range(14, 46)}
    table["a", 30] = np.array([8, 8, 8, 8])
    assert yellow_cutoff(table, ["a", "b"]) == 30 and yellow_cutoff(table, ["b"]) == 14     # b alone never sees a's best
    assert orange_cutoff(np.array([10.0, 50, 30, 20]), np.array([True, False, True, False])) == 30
    assert orange_cutoff(np.array([10.0]), np.array([False])) == float("inf")
