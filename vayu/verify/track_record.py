"""One track record over every season scored so far, for the success rates quoted to forecasters.

    uv run vayu track-record

2021-24 comes from `vayu rain-rule` (each year scored with cut-offs from the other three); 2025 and 2026 from the replays,
scored with the cut-offs in the config, which never saw those years. So no season is scored with cut-offs learned on it.
Why it exists: docs/test_2026.md (the day-1 rate from 2021-24 alone did not hold in 2026).
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from vayu.config import data_path
from vayu.verify.corrected_mm import near_heavy
from vayu.verify.imd_obs import series_file
from vayu.verify.season_test import RULES, counts, drop_unobserved

SEASONS = {"2025": ["monsoon_2025_aug", "monsoon_2025_sep_gefs", "monsoon_2025_junjul_gefs"], "2026": ["monsoon_2026_gefs"]}
SUMS = ["heavy", "caught", "warnings", "false", "yellow_n", "yellow_true", "orange_n", "orange_true"]


def season_rows(replays: list[pd.DataFrame], imd: pd.DataFrame, thr: float) -> pd.DataFrame:
    """Counts per forecast day and rule, added over the replays of one season, plus how often each colour came true."""
    parts = []
    for rep in replays:
        rep = drop_unobserved(rep, imd)
        rep["near"] = near_heavy(rep, imd, thr)
        c = counts(rep, imd, thr)
        for colour in ("yellow", "orange"):
            for name, val in (("n", lambda x: len(x)), ("true", lambda x: int(x["near"].sum()))):
                c[f"{colour}_{name}"] = [val(rep[(rep["lead_day"] == d) & (rep[RULES[r]] == colour)])
                                         for d, r in zip(c["lead_day"], c["rule"])]
        parts.append(c)
    return pd.concat(parts).groupby(["lead_day", "rule"], as_index=False)[SUMS].sum()


def learning_rows(rain_rule: pd.DataFrame) -> pd.DataFrame:
    """The held-out 2021-24 scores of the rain rule, in the same columns."""
    k = rain_rule.copy()
    for c in ("yellow", "orange"):
        k[f"{c}_true"] = (k[f"{c}_n"] * k[f"{c}_came_true"].fillna(0)).round().astype(int)
    return k.assign(rule="forecast rain")[["lead_day", "rule", *SUMS]]


def came_true(record: pd.DataFrame) -> dict[str, list[float]]:
    """Share of yellow and orange proposals followed by heavy rain, by forecast day, all seasons together."""
    t = record[record["rule"] == "forecast rain"].groupby("lead_day")[SUMS].sum()
    return {c: [round(float(r[f"{c}_true"] / r[f"{c}_n"]), 2) for _, r in t.iterrows() if r[f"{c}_n"]] for c in ("yellow", "orange")}


def build(cfg: dict[str, Any]) -> pd.DataFrame:
    out, obs, thr = data_path(cfg, "outputs"), data_path(cfg, "obs"), float(cfg["hazards"]["rain_24h_mm"]["heavy"])

    def replay(event: str) -> pd.DataFrame:
        return pd.read_csv(out / "replay" / "gefs" / event / "talukas.csv")

    final = pd.read_csv(obs / "imd_final_talukas_2021_2024.csv")
    old = []
    for event in cfg["hindcast"]["events"]:
        year = event.split("_")[1]
        old.append(season_rows([replay(event)], final[final["date"].str.startswith(year)], thr))
    old = pd.concat(old).query("rule != 'forecast rain'").groupby(["lead_day", "rule"], as_index=False)[SUMS].sum()
    rows = [learning_rows(pd.read_csv(out / "hindcast" / "rain_rule_2021_24.csv")).assign(season="2021–24"), old.assign(season="2021–24")]
    for season, events in SEASONS.items():
        rows.append(season_rows([replay(e) for e in events], pd.read_csv(series_file(obs, int(season))), thr).assign(season=season))
    df = pd.concat(rows, ignore_index=True)
    return df[["season", "lead_day", "rule", *SUMS]].sort_values(["lead_day", "season", "rule"], ascending=[True, True, False], ignore_index=True)
