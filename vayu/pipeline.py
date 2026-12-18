"""DETECT -> ALERT for one lead day: EFI field plus per-unit colour proposals with reasons.

Used by both the synthetic demo and real replays, so the dashboard code path is the same.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

import numpy as np

from vayu.alert.aggregate import unit_probabilities, unit_stat
from vayu.alert.imd import propose_colour, rain_exceedance
from vayu.alert.reasons import Proposal, reason
from vayu.detect.efi import efi


def propose_rain(
    rain24: np.ndarray,            # (member, lat, lon) mm for one lead day
    clim_q: np.ndarray,            # (n_quantiles, lat, lon) model-climate quantiles, same lead day & season
    mask: np.ndarray,              # (lat, lon) unit ids
    unit_names: list[str],
    unit_names_mr: list[str | None],
    cfg: dict[str, Any],
    valid_date: str,
    lead_day: int,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    # Lagged members end before day 10 (NCMRWF stops at +240 h): use only members present on this day.
    rain24 = np.asarray(rain24, dtype=float)
    rain24 = rain24[~np.all(np.isnan(rain24), axis=tuple(range(1, rain24.ndim)))]
    thresholds = cfg["hazards"]["rain_24h_mm"]
    rules = cfg["colour_rules"]["rain"]
    efi_field = efi(rain24, clim_q)
    exceed = rain_exceedance(rain24, thresholds)
    n_units = len(unit_names)
    probs = {cat: unit_probabilities(flags, mask, n_units) for cat, flags in exceed.items()}
    efi_unit = unit_stat(efi_field, mask, n_units, "max")
    m = rain24.shape[0]

    rows = []
    for u, name in enumerate(unit_names):
        colour, cat, p = propose_colour({c: probs[c][u] for c in probs}, rules)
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
            threshold_text=f"≥{thresholds[cat]} mm / 24 h" if cat else None,
        )
        rows.append({
            **asdict(prop),
            **{f"p_{c}": float(probs[c][u]) for c in probs},
            "reason_en": reason(prop, "en"),
            "reason_mr": reason(prop, "mr"),
            "status": "proposed",
        })
    return efi_field, rows
