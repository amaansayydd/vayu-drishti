from pathlib import Path

import pandas as pd

from vayu.config import load_config
from vayu.verify.track_record import came_true, learning_rows, season_rows

CSV = Path(__file__).resolve().parent.parent / "dashboard" / "demo_data" / "track_record_2021_26.csv"


def test_quoted_success_rates_are_the_measured_ones():
    """The rates shown to forecasters must be the ones in the published track record, not typed in by hand."""
    rule, got = load_config()["colour_rules"]["rain_mean"], came_true(pd.read_csv(CSV))
    assert rule["yellow"]["came_true"] == got["yellow"] and rule["orange"]["came_true"] == got["orange"]


def test_season_rows_add_replays_and_count_colours():
    days = [f"2026-06-{d:02d}" for d in range(1, 21)]
    imd = pd.DataFrame({"taluka": "Loha", "date": days, "mean_mm": [100.0 if d == "2026-06-06" else 1.0 for d in days]})

    def rep(valid, colour):
        return pd.DataFrame({"unit": "Loha", "init_date": valid, "valid_date": valid, "lead_day": 1, "colour": colour,
                             "colour_efi": "green", "absolute": "green"}, index=[0])

    r = season_rows([rep("2026-06-06", "orange"), rep("2026-06-12", "yellow")], imd, 64.5).set_index("rule")
    assert r.loc["forecast rain", ["warnings", "false", "yellow_n", "yellow_true", "orange_n", "orange_true"]].tolist() == [2, 1, 1, 0, 1, 1]
    assert r.loc["EFI (old rule)", "warnings"] == 0


def test_learning_rows_turn_shares_back_into_counts():
    k = pd.DataFrame({"lead_day": [1, 4], "heavy": 194, "caught": [118, 65], "warnings": [307, 258], "false": [190, 193],
                      "yellow_n": [205, 258], "yellow_came_true": [69 / 205, 65 / 258], "orange_n": [102, 0], "orange_came_true": [48 / 102, None]})
    r = learning_rows(k)
    assert r["yellow_true"].tolist() == [69, 65] and r["orange_true"].tolist() == [48, 0]
