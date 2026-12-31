"""Score one whole season's replay with the colour rules left as they are. Protocol: docs/test_2026.md.

    uv run vayu event --name monsoon_2026_gefs
    uv run vayu obs-rain --start 2026-05-31 --end 2026-10-10
    uv run vayu replay --event monsoon_2026_gefs
    uv run vayu season-test --event monsoon_2026_gefs

Nothing is fitted here. The forecast-rain colours (`colour`) are compared with the old EFI colours (`colour_efi`).
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from vayu.replay import verify, verify_district
from vayu.verify.corrected_mm import auc, near_heavy
from vayu.verify.hindcast import block_difference, csi

RULES = {"forecast rain": "colour", "EFI (old rule)": "colour_efi"}


def drop_unobserved(replay: pd.DataFrame, imd: pd.DataFrame, tolerance_days: int = 1) -> pd.DataFrame:
    """Leave out forecasts that cannot be judged: IMD has no value for that taluka on any one day of the ±1 day window."""
    seen = {(u, pd.Timestamp(d)) for u, d, v in zip(imd["taluka"], imd["date"], imd["mean_mm"]) if pd.notna(v)}
    shifts = [pd.Timedelta(days=k) for k in range(-tolerance_days, tolerance_days + 1)]
    ok = [all((u, pd.Timestamp(d) + s) in seen for s in shifts) for u, d in zip(replay["unit"], replay["valid_date"])]
    return replay[ok].reset_index(drop=True)


def counts(df: pd.DataFrame, imd: pd.DataFrame, thr: float) -> pd.DataFrame:
    """Per forecast day and rule: heavy-rain taluka-days, caught, warnings, false, CSI."""
    rows = []
    for rule, col in RULES.items():
        for _, s in verify(df, imd, thr, flag=col).iterrows():
            heavy, caught, warned, true = (int(s[c]) for c in ("heavy_taluka_days", "detected", "flags", "flags_near_heavy_rain"))
            union = warned + heavy - caught
            rows.append({"lead_day": int(s["lead_day"]), "rule": rule, "heavy": heavy, "caught": caught, "warnings": warned,
                         "false": warned - true, "CSI": true / union if union else np.nan})
    return pd.DataFrame(rows).sort_values(["lead_day", "rule"], ascending=[True, False], ignore_index=True)


def true_share(flag: np.ndarray, near: np.ndarray) -> float:
    f = np.asarray(flag, bool)
    return float(np.asarray(near, bool)[f].mean()) if f.any() else float("nan")


def score_season(cfg: dict[str, Any], replay: pd.DataFrame, imd: pd.DataFrame) -> dict[str, Any]:
    th = cfg["hazards"]["rain_24h_mm"]
    heavy, very = float(th["heavy"]), float(th["very_heavy"])
    df = drop_unobserved(replay, imd)
    df["near"], df["near_very"] = near_heavy(df, imd, heavy), near_heavy(df, imd, very)
    df["year"], df["month"] = df["init_date"].str[:4], df["init_date"].str[5:7]
    for rule, col in RULES.items():
        df[rule] = df[col] != "green"
    df["never"] = False                                   # lets block_difference give an interval for one share alone

    by_month = pd.concat([counts(g[g["lead_day"] <= 3], imd, heavy).assign(month=m) for m, g in df.groupby("month")],
                         ignore_index=True)
    district = pd.concat([verify_district(df, imd, heavy, column=c).assign(rule=r) for r, c in RULES.items()], ignore_index=True)
    quoted = cfg["colour_rules"]["rain_mean"]
    colours, differences, aucs = [], [], []
    for lead, g in df.groupby("lead_day"):
        for colour in ("yellow", "orange"):
            x = g[g["colour"] == colour]
            q = quoted[colour]["came_true"]
            colours.append({"lead_day": lead, "colour": colour, "proposals": len(x), "heavy_followed": x["near"].mean(),
                            "very_heavy_followed": x["near_very"].mean(), "quoted_2021_24": q[lead - 1] if lead <= len(q) else np.nan})
        if lead > 3:
            continue
        g = g.reset_index(drop=True)
        d = block_difference(g, *RULES, csi)
        a = block_difference(g, "ens_mean_mm", "efi", auc)
        s = block_difference(g, "forecast rain", "never", lambda f, e: true_share(f, e) if np.any(f) else 0.0)
        for what, (v, lo, hi) in (("CSI, rain minus EFI", d), ("AUC, rain minus EFI", a), ("share of rain warnings that came true", s)):
            differences.append({"lead_day": lead, "what": what, "value": v, "low": lo, "high": hi})
        aucs.append({"lead_day": lead, "forecast rain": auc(g["ens_mean_mm"], g["near"]), "EFI": auc(g["efi"], g["near"])})
    return {"left_out": len(replay) - len(df), "forecasts": len(df),
            "talukas": counts(df, imd, heavy), "by_month": by_month, "district": district,
            "colours": pd.DataFrame(colours), "auc": pd.DataFrame(aucs), "intervals": pd.DataFrame(differences)}
