"""EFI against millimetre rules on the 2021-24 monsoons, each year held out. Protocol: docs/hindcast_2021_24.md.

    uv run vayu obs-years
    uv run vayu replay --event monsoon_2021_gefs      # ... 2022, 2023, 2024
    uv run vayu hindcast

"Held out" for a year means: its EFI climate, its millimetre correction and (for the equal-warnings comparison) its
cut-offs all come from the other three years.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from vayu.replay import source_settings, verify
from vayu.verify.corrected_mm import (auc, corrected_probability, fit_equivalents, matching_cutoff, member_taluka_rain,
                                      near_heavy)

KEYS = ["init_date", "valid_date", "lead_day", "unit"]
SCORES = {"EFI": "efi", "plain mean rain": "ens_mean_mm", "corrected mm": "p_corrected"}


def held_out_probability(rain: pd.DataFrame, imd: pd.DataFrame, threshold_mm: float) -> pd.Series:
    """Share of members above the corrected threshold, with each year's correction fitted on the other years."""
    year = rain["init_date"].str[:4]
    return pd.concat([corrected_probability(rain[year == y], fit_equivalents(rain[year != y], imd, threshold_mm))
                      for y in sorted(year.unique())]).reindex(rain.index)


def equal_warning_flags(d1: pd.DataFrame) -> pd.DataFrame:
    """Day-1 warnings for the mm rules, cut to give as many warnings as the EFI rule on the OTHER years."""
    out = pd.DataFrame(False, index=d1.index, columns=["plain mean rain", "corrected mm"])
    for y in d1["year"].unique():
        other, own = d1[d1["year"] != y], d1["year"] == y
        n = int(other["EFI"].sum())
        if not n:
            continue
        cut = np.sort(other["ens_mean_mm"].to_numpy())[::-1][n - 1]
        out.loc[own, "plain mean rain"] = d1.loc[own, "ens_mean_mm"] >= cut
        k = matching_cutoff(other["p_corrected"].to_numpy(), n, int(d1["members_total"].iloc[0]))
        out.loc[own, "corrected mm"] = d1.loc[own, "p_corrected"] >= k - 1e-9
    return out


def csi(flag: np.ndarray, event: np.ndarray) -> float:
    """Warned and near heavy rain / (warned or near heavy rain), per taluka-day."""
    f, e = np.asarray(flag, bool), np.asarray(event, bool)
    return float((f & e).sum() / (f | e).sum()) if (f | e).any() else float("nan")


def block_difference(df: pd.DataFrame, a: str, b: str, score, block_days: int = 5, n: int = 2000,
                     seed: int = 0) -> tuple[float, float, float]:
    """score(a) − score(b) with a 95 % interval, resampling blocks of consecutive days within each year."""
    day = pd.to_datetime(df["valid_date"])
    start = day.groupby(df["year"]).transform("min")
    key = df["year"].astype(str) + "/" + ((day - start).dt.days // block_days).astype(str)
    idx = list(pd.Series(np.arange(len(df))).groupby(key.to_numpy()).apply(lambda s: s.to_numpy()))
    A, B, E = df[a].to_numpy(), df[b].to_numpy(), df["near"].to_numpy(bool)
    rng, diffs = np.random.default_rng(seed), []
    for _ in range(n):
        i = np.concatenate([idx[j] for j in rng.integers(len(idx), size=len(idx))])
        diffs.append(score(A[i], E[i]) - score(B[i], E[i]))
    lo, hi = np.nanpercentile(diffs, [2.5, 97.5])
    return score(A, E) - score(B, E), float(lo), float(hi)


def _counts(m: pd.DataFrame, imd: pd.DataFrame, thr: float, flags: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    rows = []
    for group, g in ([("all", m)] if by is None else m.groupby(by)):
        for rule in flags:
            # Year by year, so that verify() never counts heavy days outside the replayed seasons.
            v = pd.concat([verify(x, imd, thr, flag=flags.loc[x.index, rule]) for _, x in g.groupby("year")])
            for lead, s in v.groupby("lead_day"):
                heavy, caught, warned = (int(s[c].sum()) for c in ("heavy_taluka_days", "detected", "flags"))
                rows.append({**({by: group} if by else {}), "lead_day": lead, "rule": rule, "heavy": heavy,
                             "caught": caught, "warnings": warned,
                             "false": warned - int(s["flags_near_heavy_rain"].sum())})
    return pd.DataFrame(rows)


def run(cfg: dict[str, Any], zarr_root: Path, out_root: Path, imd: pd.DataFrame, talukas) -> dict[str, Any]:
    h, thr = cfg["hindcast"], float(cfg["hazards"]["rain_24h_mm"]["heavy"])
    src = source_settings(cfg, h["events"][0])[0]
    rain = pd.concat([member_taluka_rain(cfg, e, zarr_root, talukas) for e in h["events"]], ignore_index=True)
    rain["p_corrected"] = held_out_probability(rain, imd, thr)
    replay = pd.concat([pd.read_csv(out_root / "replay" / src / e / "talukas.csv") for e in h["events"]], ignore_index=True)
    m = replay.merge(rain.drop(columns="members"), on=KEYS, how="inner", validate="1:1")
    if len(m) != len(replay):
        raise ValueError("Forecasts on disk do not match the replays; rerun `vayu replay` for the 2021-24 events")
    m["year"], m["month"] = m["init_date"].str[:4], m["valid_date"].str[5:7]
    m["near"] = near_heavy(m, imd, thr)
    m["EFI"] = m["colour_efi"] != "green"
    frozen = pd.DataFrame({"EFI": m["EFI"], "plain mean rain": m["ens_mean_mm"] >= h["mean_rain_min_mm"],
                           "corrected mm": m["p_corrected"] >= h["corrected_min_members"] / m["members_total"] - 1e-9})
    d1 = m[m["lead_day"] == 1].reset_index(drop=True)
    equal = equal_warning_flags(d1).assign(EFI=d1["EFI"])[list(SCORES)]
    aucs = [{"years": y, "lead_day": lead, "near_heavy": int(g["near"].sum()), "taluka_days": len(g),
             **{k: auc(g[c], g["near"]) for k, c in SCORES.items()}}
            for y, x in [("all", m), *m.groupby("year")] for lead, g in x.groupby("lead_day")]
    flags = d1.assign(**{f"eq {k}": equal[k] for k in equal})
    return {
        "data": m.assign(**{f"warn {k}": frozen[k] for k in frozen}),
        "tables": {
            "AUC (0.5 = chance)": pd.DataFrame(aucs),
            "Cut-offs carried over from August 2025": _counts(m, imd, thr, frozen),
            "Same, day 1, by year": _counts(d1, imd, thr, frozen[(m["lead_day"] == 1).to_numpy()].reset_index(drop=True), "year"),
            "Equal warnings (cut-offs from the other years), day 1": _counts(d1, imd, thr, equal),
        },
        "differences": {
            "AUC, EFI minus plain mean rain (DECIDING)": block_difference(d1, "efi", "ens_mean_mm", auc),
            "AUC, EFI minus corrected mm": block_difference(d1, "efi", "p_corrected", auc),
            "CSI at equal warnings, EFI minus plain mean rain": block_difference(flags, "eq EFI", "eq plain mean rain", csi),
            "CSI at equal warnings, EFI minus corrected mm": block_difference(flags, "eq EFI", "eq corrected mm", csi),
        },
    }
