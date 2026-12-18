import datetime as dt
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from vayu.alert.cap import CAP_NS, build_alert
from vayu.alert.imd import _consecutive, heatwave_days, propose_colour
from vayu.alert.aggregate import unit_probabilities
from vayu.alert.reasons import Proposal, reason
from vayu.climate.model_climate import climate_dates
from vayu.config import load_config
from vayu.detect.efi import climate_quantiles, efi, sot
from vayu.ingest.tigge import build_requests, shift_steps
from vayu.sharpen.baselines import bicubic, block_mean, conservation_error, conserve
from vayu.verify.scores import crps_ensemble, fss, pod_far

RNG = np.random.default_rng(0)
CFG = load_config()


# ---------- EFI / SOT ----------
def test_efi_zero_when_forecast_matches_climate():
    clim = RNG.normal(size=(20000, 3, 3))
    ens = RNG.normal(size=(2000, 3, 3))
    assert np.allclose(efi(ens, climate_quantiles(clim)), 0.0, atol=0.05)


def test_efi_limits():
    q = climate_quantiles(RNG.normal(size=(5000, 2)))
    assert np.all(efi(np.full((23, 2), 100.0), q) > 0.95)
    assert np.all(efi(np.full((23, 2), -100.0), q) < -0.95)


def test_efi_nan_for_degenerate_climate():
    q = climate_quantiles(np.zeros((500, 2)))
    assert np.all(np.isnan(efi(np.ones((23, 2)), q)))


def test_sot_sign():
    clim = RNG.normal(size=(20000,))
    q90, q99 = np.quantile(clim, [0.9, 0.99])
    assert sot(np.full(23, 5.0), q90, q99) > 0
    assert sot(RNG.normal(size=23), q90, q99) < 0


# ---------- model climate ----------
def test_climate_dates_holdout_and_upgrade_split():
    target = dt.date(2025, 8, 28)
    d = climate_dates(target, range(2018, 2026), 15, [dt.date(2020, 6, 11)])
    assert all(x.year != 2025 for x in d)
    assert all(x >= dt.date(2020, 6, 11) for x in d)
    assert len(d) == 5 * 31  # 2020..2024


def test_climate_dates_before_upgrade():
    d = climate_dates(dt.date(2020, 5, 20), range(2018, 2025), 15, [dt.date(2020, 6, 11)])
    assert all(x < dt.date(2020, 6, 11) for x in d) and len(d) == 2 * 31  # 2018, 2019 only


# ---------- IMD rules / aggregation ----------
def test_consecutive_days():
    f = np.array([[0, 1, 1, 0, 1]], bool)
    assert _consecutive(f, 2).tolist() == [[False, True, True, False, False]]


def test_heatwave_absolute_only():
    t = np.full((2, 3, 1, 1), 46.0)
    out = heatwave_days(t, None, CFG["hazards"]["heatwave"])
    assert out["heatwave"].all() and not out["severe_heatwave"].any()


def test_propose_colour_order():
    rules = CFG["colour_rules"]["rain"]
    assert propose_colour({"heavy": 0.9, "very_heavy": 0.6, "extremely_heavy": 0.1}, rules)[0] == "orange"
    assert propose_colour({"heavy": 0.2}, rules)[0] == "green"


def test_unit_probabilities():
    mask = np.array([[0, 0], [1, np.nan]])
    flags = np.zeros((4, 2, 2), bool)
    flags[:3, 0, 0] = True
    assert unit_probabilities(flags, mask, 2).tolist() == [0.75, 0.0]


# ---------- reasons / CAP ----------
def _prop(colour="orange", cat="very_heavy"):
    return Proposal("Nanded", "नांदेड", colour, cat, 15, 23, "2025-08-28", 3, 0.81, "≥115.6 mm / 24 h")


def test_reason_both_languages():
    assert "15 of 23" in reason(_prop(), "en")
    assert "23 पैकी 15" in reason(_prop(), "mr")


def test_cap_structure_and_status_guard():
    sent = dt.datetime(2025, 8, 25, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))
    xml = build_alert(_prop(), "test@prototype.invalid", sent)
    root = ET.fromstring(xml)
    ns = {"c": CAP_NS}
    assert root.find("c:status", ns).text == "Test"
    assert root.find("c:sent", ns).text == "2025-08-25T09:00:00+05:30"
    infos = root.findall("c:info", ns)
    assert [i.find("c:language", ns).text for i in infos] == ["en-IN", "mr-IN"]
    assert infos[0].find("c:severity", ns).text == "Severe"
    with pytest.raises(ValueError):
        build_alert(_prop(), "x", sent, status="Actual")
    with pytest.raises(ValueError):
        build_alert(_prop("green", None), "x", sent)


# ---------- sharpening ----------
def test_conservation_exact_and_nonnegative():
    coarse = RNG.gamma(0.8, 10.0, size=(5, 6))
    coarse[0, 0] = 0.0
    fine = conserve(bicubic(coarse, 4) + RNG.normal(0, 3, size=(20, 24)), coarse, 4)
    assert conservation_error(fine, coarse, 4) < 1e-9
    assert fine.min() >= 0.0
    assert np.allclose(block_mean(fine, 4), coarse)


# ---------- scores ----------
def test_scores():
    a = RNG.random((30, 30)) > 0.7
    assert fss(a, a, 5) == pytest.approx(1.0)
    pod, far = pod_far(a, a)
    assert pod == 1.0 and far == 0.0
    assert crps_ensemble(np.zeros((10, 3)), np.zeros(3)).tolist() == [0.0, 0.0, 0.0]


# ---------- TIGGE requests ----------
def test_tigge_requests(tmp_path):
    assert shift_steps("0/to/240/by/6", 12) == "12/to/252/by/6"
    reqs = build_requests(CFG, dt.date(2025, 8, 28), tmp_path)
    assert len(reqs) == 6  # 2 params x (cf, pf, lagged pf)
    lag = [r for r in reqs if "lag12" in r["target"]]
    assert all(r["date"] == "2025-08-27" and r["time"] == "12:00:00" for r in lag)
    assert all(r["area"] == "22.5/72.5/15.5/81.0" for r in reqs)


# ---------- end-to-end synthetic ----------
def test_demo_pipeline_runs():
    from vayu.demo import synthetic_case

    case = synthetic_case(CFG)
    assert len(case["rows"]) == 9
    assert {r["colour"] for r in case["rows"]} <= {"green", "yellow", "orange", "red"}
