"""IMD hazard rules applied inside each ensemble member, and colour proposals from member probabilities.

The tool only *proposes* a colour; an IMD forecaster decides. Probability thresholds in the
config are placeholders until the 2025 replay gives reliability/ROC curves.
"""

from __future__ import annotations

from typing import Any

import numpy as np

COLOURS = ("green", "yellow", "orange", "red")


def rain_exceedance(daily_rain_mm: np.ndarray, thresholds: dict[str, float]) -> dict[str, np.ndarray]:
    """Per-member boolean exceedance for each IMD rain category. Input shape (member, ...)."""
    return {cat: np.asarray(daily_rain_mm) >= thr for cat, thr in thresholds.items()}


def heatwave_days(
    tmax_c: np.ndarray,
    normal_c: np.ndarray | None,
    rules: dict[str, Any],
) -> dict[str, np.ndarray]:
    """IMD plains heatwave criteria per member, per day, per cell.

    tmax_c: (member, day, lat, lon) daily maximum temperature in deg C.
    normal_c: (day, lat, lon) climatological normal Tmax, or None (then only the absolute rule applies).
    A day counts only if the criterion also holds on the required number of consecutive days.
    """
    t = np.asarray(tmax_c, dtype=float)
    if normal_c is not None:
        dep = t - np.asarray(normal_c, dtype=float)[None, ...]
        hw = ((t >= rules["min_tmax_c"]) & (dep >= rules["departure_c"])) | (t >= rules["absolute_c"])
        severe = ((t >= rules["min_tmax_c"]) & (dep >= rules["severe_departure_c"])) | (t >= rules["severe_absolute_c"])
    else:
        hw = t >= rules["absolute_c"]
        severe = t >= rules["severe_absolute_c"]
    k = int(rules.get("consecutive_days", 1))
    return {"heatwave": _consecutive(hw, k), "severe_heatwave": _consecutive(severe, k)}


def _consecutive(flags: np.ndarray, k: int, day_axis: int = 1) -> np.ndarray:
    """True on a day if that day and the following k-1 days are all True (run starts and run members)."""
    if k <= 1:
        return flags
    f = np.moveaxis(flags, day_axis, 0)
    n = f.shape[0]
    run_start = np.zeros_like(f)
    for d in range(n - k + 1):
        run_start[d] = np.all(f[d : d + k], axis=0)
    out = np.zeros_like(f)
    for d in range(n):
        for j in range(k):
            if d - j >= 0:
                out[d] |= run_start[d - j]
    return np.moveaxis(out, 0, day_axis)


def propose_colour(probs: dict[str, float], rules: dict[str, dict[str, Any]]) -> tuple[str, str | None, float]:
    """Highest colour whose rule is met. Returns (colour, category, probability)."""
    for colour in ("red", "orange", "yellow"):
        rule = rules.get(colour)
        if rule is None:
            continue
        p = float(probs.get(rule["category"], 0.0))
        if p >= rule["min_prob"]:
            return colour, rule["category"], p
    return "green", None, 0.0


def propose_colour_rain(mm: float, lead_day: int, rules: dict[str, dict[str, Any]]) -> tuple[str, float | None, float | None]:
    """Highest colour whose forecast-rain cut-off for this lead day is reached.
    Returns (colour, cut-off in mm, share of such proposals that came true on 2021-24)."""
    if mm is None or np.isnan(mm):
        return "green", None, None
    for colour in ("red", "orange", "yellow"):
        rule = rules.get(colour)
        if rule is None:
            continue
        cuts = rule["min_mm"]
        if lead_day > len(cuts) and not rule.get("later_days"):
            continue
        cut = float(cuts[min(lead_day, len(cuts)) - 1])
        if mm >= cut:
            shares = rule.get("came_true") or []
            return colour, cut, float(shares[lead_day - 1]) if lead_day <= len(shares) else None
    return "green", None, None


def propose_colour_efi(efi: float, sot: float, rules: dict[str, dict[str, float]]) -> str:
    """Highest colour whose EFI (and optional SOT) rule is met; green if EFI is missing."""
    if efi is None or np.isnan(efi):
        return "green"
    for colour in ("red", "orange", "yellow"):
        rule = rules.get(colour)
        if rule is None or efi < rule["min_efi"]:
            continue
        if "min_sot" in rule and not (sot is not None and not np.isnan(sot) and sot >= rule["min_sot"]):
            continue
        return colour
    return "green"
