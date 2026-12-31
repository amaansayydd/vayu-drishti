import numpy as np
import pandas as pd

from vayu.config import load_config
from vayu.verify.imd_obs import series_file
from vayu.verify.season_test import counts, drop_unobserved, score_season

CFG = load_config()
DAYS = pd.date_range("2026-06-01", "2026-06-20").strftime("%Y-%m-%d").tolist()


def _imd(rain: dict[str, float], missing=()):
    return pd.DataFrame([{"date": d, "taluka": "Loha", "mean_mm": np.nan if d in missing else rain.get(d, 0.0)} for d in DAYS])


def _replay(warned: dict[str, str], efi=()):
    return pd.DataFrame([{"init_date": d, "valid_date": d, "lead_day": 1, "unit": "Loha", "colour": warned.get(d, "green"),
                          "colour_efi": "yellow" if d in efi else "green", "ens_mean_mm": 40.0 if d in warned else 5.0,
                          "efi": 0.7 if d in efi else 0.1} for d in DAYS[1:-1]])


def test_forecasts_without_observations_are_left_out_not_called_false():
    rep = _replay({"2026-06-10": "yellow", "2026-06-15": "yellow"})
    imd = _imd({"2026-06-11": 80.0}, missing=["2026-06-16"])
    kept = drop_unobserved(rep, imd)
    assert set(rep["valid_date"]) - set(kept["valid_date"]) == {"2026-06-15", "2026-06-16", "2026-06-17"}
    rain = counts(kept, imd, 64.5).query("rule == 'forecast rain'").iloc[0]
    assert (rain["heavy"], rain["caught"], rain["warnings"], rain["false"]) == (1, 1, 1, 0) and rain["CSI"] == 1.0


def test_days_outside_the_imd_file_are_left_out_too():
    kept = drop_unobserved(_replay({}).assign(valid_date=lambda d: d["valid_date"].replace("2026-06-19", "2026-06-25")), _imd({}))
    assert "2026-06-25" not in set(kept["valid_date"])


def test_season_scores_both_rules_and_checks_the_quoted_shares():
    r = score_season(CFG, _replay({"2026-06-05": "orange", "2026-06-12": "yellow"}, efi=["2026-06-12"]),
                     _imd({"2026-06-06": 120.0}))
    t = r["talukas"].set_index("rule")
    assert t.loc["forecast rain", ["caught", "warnings", "false"]].tolist() == [1, 2, 1]
    assert t.loc["EFI (old rule)", ["caught", "warnings", "false"]].tolist() == [0, 1, 1]
    c = r["colours"].set_index("colour")
    assert c.loc["orange", "heavy_followed"] == 1 and c.loc["orange", "very_heavy_followed"] == 1 and c.loc["yellow", "heavy_followed"] == 0
    assert c.loc["yellow", "quoted"] == CFG["colour_rules"]["rain_mean"]["yellow"]["came_true"][0] and r["left_out"] == 0
    share = r["intervals"].set_index("what").loc["share of rain warnings that came true"]
    assert share["value"] == 0.5 and share["low"] <= 0.5 <= share["high"]


def test_series_file_is_chosen_by_year(tmp_path):
    for name, n in (("2025-06-01_2025-09-30", 9), ("2026-05-31_2026-10-03", 9), ("2026-06-01_2026-06-02", 2)):
        (tmp_path / f"imd_rain_talukas_{name}.csv").write_text("x" * n)
    assert series_file(tmp_path, 2025).name.startswith("imd_rain_talukas_2025")
    assert series_file(tmp_path, 2026).name.endswith("2026-10-03.csv") and series_file(tmp_path, 2027) is None
