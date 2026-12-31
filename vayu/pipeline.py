"""DETECT -> ALERT for one lead day: EFI field plus per-unit colour proposals with reasons.

Used by both the synthetic demo and real replays, so the dashboard code path is the same.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import asdict
from typing import Any

import numpy as np

from vayu.alert.aggregate import unit_probabilities, unit_stat
from vayu.alert.imd import COLOURS, propose_colour, propose_colour_efi, propose_colour_rain, rain_exceedance
from vayu.alert.reasons import Proposal, reason
from vayu.detect.efi import efi, sot


def propose_rain(
    rain24: np.ndarray,            # (member, lat, lon) mm for one lead day
    clim_q: np.ndarray | None,     # (n_quantiles, lat, lon) model-climate quantiles, same lead day & season; None = no EFI
    mask: np.ndarray,              # (lat, lon) unit ids
    unit_names: list[str],
    unit_names_mr: list[str | None],
    cfg: dict[str, Any],
    valid_date: str,
    lead_day: int,
    source: str = "gefs",         # forecast model; the rain-amount cut-offs only fit the model they were learned on
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    # Lagged members end before day 10 (NCMRWF stops at +240 h): use only members present on this day.
    rain24 = np.asarray(rain24, dtype=float)
    rain24 = rain24[~np.all(np.isnan(rain24), axis=tuple(range(1, rain24.ndim)))]
    thresholds = cfg["hazards"]["rain_24h_mm"]
    rules = cfg["colour_rules"]["rain"]
    efi_field = efi(rain24, clim_q) if clim_q is not None else np.full(rain24.shape[1:], np.nan)
    exceed = rain_exceedance(rain24, thresholds)
    n_units = len(unit_names)
    probs = {cat: unit_probabilities(flags, mask, n_units) for cat, flags in exceed.items()}
    efi_unit = unit_stat(efi_field, mask, n_units, "max")
    m = rain24.shape[0]
    efi_rules = cfg["colour_rules"].get("rain_efi") if clim_q is not None else None
    if efi_rules:
        n = clim_q.shape[0]
        q90 = 0.5 * (clim_q[int(0.9 * n) - 1] + clim_q[int(0.9 * n)])   # midpoint levels: 0.895 and 0.905
        q99 = 0.5 * (clim_q[int(0.99 * n) - 1] + clim_q[int(0.99 * n)])
        sot_unit = unit_stat(sot(rain24, q90, q99), mask, n_units, "max")
        p_above_q90 = unit_probabilities(rain24 >= q90, mask, n_units)
        p_above_q99 = unit_probabilities(rain24 >= q99, mask, n_units)

    rain_rules = cfg["colour_rules"].get("rain_mean")
    if rain_rules and rain_rules.get("model") != source:
        rain_rules = None
    # The success rates come from monsoon runs only: a run started in any other month has no track record to quote.
    run_date = dt.date.fromisoformat(valid_date) - dt.timedelta(days=lead_day - 1)
    in_season = rain_rules is not None and run_date.month in rain_rules["learned_months"]
    member_mm = np.stack([unit_stat(x, mask, n_units, "mean") for x in rain24])          # (member, unit)
    mean_mm = unit_stat(np.nanmean(rain24, axis=0), mask, n_units, "mean")

    rows = []
    for u, name in enumerate(unit_names):
        colour, cat, p = propose_colour({c: probs[c][u] for c in probs}, rules)
        threshold_text = f"≥{thresholds[cat]} mm / 24 h" if cat else None
        e_colour = propose_colour_efi(efi_unit[u], sot_unit[u], efi_rules) if efi_rules else "green"
        # What the old rule (fixed mm or EFI) gives; unknown without a climate.
        colour_efi = max(colour, e_colour, key=COLOURS.index) if clim_q is not None else None
        by_rain: dict[str, float | None] = {}
        if rain_rules:
            r_colour, cut, came_true = propose_colour_rain(mean_mm[u], lead_day, rain_rules)
            if COLOURS.index(r_colour) > COLOURS.index(colour):
                colour, cat, p = r_colour, "heavy", float((member_mm[:, u] >= cut).mean())
                threshold_text = f"≥{cut:.0f} mm"
                by_rain = {"rain_mm": float(mean_mm[u]), "cutoff_mm": cut,
                           "came_true": came_true if in_season else None}
        elif COLOURS.index(e_colour) > COLOURS.index(colour):
            colour, cat, p = e_colour, "unusual", float(p_above_q90[u])
            threshold_text = None
        prop = Proposal(
            unit=name,
            unit_mr=unit_names_mr[u],
            colour=colour,
            category=cat,
            members_hit=int(round(p * m)),
            members_total=m,
            valid_date=valid_date,
            lead_day=lead_day,
            efi=None if np.isnan(efi_unit[u]) else float(efi_unit[u]),
            threshold_text=threshold_text,
            **by_rain,
        )
        rows.append({
            **asdict(prop),
            "colour_efi": colour_efi,
            **{f"p_{c}": float(probs[c][u]) for c in probs},
            **({"p_above_q90": float(p_above_q90[u]), "p_above_q99": float(p_above_q99[u])} if efi_rules else {}),
            "reason_en": reason(prop, "en"),
            "reason_mr": reason(prop, "mr"),
            "status": "proposed",
        })
    return efi_field, rows
