"""Choose and test the rain cut-offs that set the warning colours. Protocol and results: docs/rain_colour_rule.md.

    uv run vayu rain-rule

GEFS is too dry at 25 km, so its mean rain is compared with cut-offs well below IMD's 64.5 mm. They are learned from
June-September 2021-24 against IMD's final rain:
- yellow: for each of forecast days 1-3, the whole mm with the best CSI for heavy rain (≥ 64.5 mm, ±1 day);
- orange: the amount GEFS reaches as often as very heavy rain (≥ 115.6 mm, ±1 day) happens;
- after day 3: day 3's yellow cut-off, no orange.
The scores hold each year out: its cut-offs come from the other three years.
"""

from __future__ import annotations

import datetime as dt
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import xarray as xr

from vayu.alert.aggregate import unit_masks_3d, unit_stat
from vayu.replay import event_dates, rain_day, verify
from vayu.verify.corrected_mm import near_heavy

CANDIDATES_MM = range(14, 46)
FITTED_DAYS = (1, 2, 3)


def _one_run(args: tuple) -> list[tuple]:
    path, init, talukas = args
    rain = xr.open_zarr(path)["rain24"].load()
    mask = unit_masks_3d(talukas, rain["longitude"].values, rain["latitude"].values)
    rows = []
    for li, lead in enumerate(rain["lead_day"].values):
        mm = unit_stat(np.nanmean(rain.values[:, li], axis=0), mask, len(talukas), "mean")
        rows += [(init.isoformat(), rain_day(init, int(lead)).isoformat(), int(lead), n, float(v))
                 for n, v in zip(talukas["name"], mm)]
    return rows


def mean_rain(cfg: dict[str, Any], zarr_dir: Path, talukas, jobs: int = 4) -> pd.DataFrame:
    """Ensemble-mean taluka rain for every 2021-24 run and all ten forecast days."""
    dates: list[dt.date] = [d for e in cfg["hindcast"]["events"] for d in event_dates(cfg, e)]
    tasks = [(zarr_dir / f"{d.isoformat()}.zarr", d, talukas) for d in dates]
    tasks = [t for t in tasks if t[0].exists()]
    with ProcessPoolExecutor(jobs) as pool:
        rows = [r for part in pool.map(_one_run, tasks, chunksize=30) for r in part]
    df = pd.DataFrame(rows, columns=["init_date", "valid_date", "lead_day", "unit", "mm"])
    return df.assign(year=df["init_date"].str[:4])


def counts(df: pd.DataFrame, imd: pd.DataFrame, flag: pd.Series, threshold_mm: float) -> np.ndarray:
    """[warnings, true warnings, heavy taluka-days, caught], summed year by year."""
    v = pd.concat([verify(g, imd, threshold_mm, flag=flag.loc[g.index]) for _, g in df.groupby("year")])
    return v[["flags", "flags_near_heavy_rain", "heavy_taluka_days", "detected"]].sum().to_numpy(int)


def csi(c: np.ndarray) -> float:
    """True warnings / (warnings + missed heavy taluka-days)."""
    warned, true, heavy, caught = c
    return float(true / (warned + heavy - caught)) if warned + heavy - caught else float("nan")


def yellow_cutoff(by_year: dict[tuple[str, int], np.ndarray], years: list[str]) -> int:
    """Whole mm with the best CSI over `years`; ties go to the lower amount."""
    return max(CANDIDATES_MM, key=lambda c: csi(np.sum([by_year[y, c] for y in years], axis=0)))


def orange_cutoff(mm: np.ndarray, near_very_heavy: np.ndarray) -> float:
    """Forecast amount reached as often as very heavy rain happens nearby (inf if it never does)."""
    n = int(np.sum(near_very_heavy))
    return float(np.sort(np.asarray(mm))[::-1][n - 1]) if n else float("inf")


def run(cfg: dict[str, Any], zarr_dir: Path, imd: pd.DataFrame, talukas) -> dict[str, Any]:
    th = cfg["hazards"]["rain_24h_mm"]
    heavy, very = float(th["heavy"]), float(th["very_heavy"])
    df = mean_rain(cfg, zarr_dir, talukas)
    df["near_heavy"], df["near_very_heavy"] = near_heavy(df, imd, heavy), near_heavy(df, imd, very)
    years = sorted(df["year"].unique())
    fits: dict[int, dict[str, Any]] = {}
    for lead in FITTED_DAYS:
        x = df[df["lead_day"] == lead]
        table = {(y, c): counts(g, imd, g["mm"] >= c, heavy) for y, g in x.groupby("year") for c in CANDIDATES_MM}
        fits[lead] = {"yellow": yellow_cutoff(table, years),
                      "orange": round(orange_cutoff(x["mm"], x["near_very_heavy"]))}
        for y in years:                                  # this year's cut-offs, learned from the other years
            o = x[x["year"] != y]
            fits[lead][y] = (yellow_cutoff(table, [z for z in years if z != y]),
                             round(orange_cutoff(o["mm"], o["near_very_heavy"])))
    scores = []
    for lead, x in df.groupby("lead_day"):
        fit = fits[min(int(lead), FITTED_DAYS[-1])]
        y_cut = x["year"].map({y: fit[y][0] for y in years})
        o_cut = x["year"].map({y: fit[y][1] for y in years}) if lead in FITTED_DAYS else np.inf
        warn, orange = x["mm"] >= y_cut, x["mm"] >= np.maximum(o_cut, y_cut)
        c = counts(x, imd, warn, heavy)
        only = warn & ~orange
        scores.append({"lead_day": lead, "heavy": c[2], "caught": c[3], "warnings": c[0], "false": c[0] - c[1],
                       "CSI": csi(c), "yellow_n": int(only.sum()), "yellow_came_true": x.loc[only, "near_heavy"].mean(),
                       "orange_n": int(orange.sum()), "orange_came_true": x.loc[orange, "near_heavy"].mean(),
                       "orange_very_heavy": x.loc[orange, "near_very_heavy"].mean()})
    return {"fits": fits, "scores": pd.DataFrame(scores)}
