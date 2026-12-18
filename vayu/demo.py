"""SYNTHETIC demo data so the dashboard runs before any real download.

Everything here is made up: a random 23-member rain forecast and model climate over a box around
Nanded, cut into a 3 x 3 grid of "demo units". Never present these numbers as results.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

import numpy as np

from vayu.pipeline import propose_rain

DEMO_UNITS = [f"Demo unit {r}{c}" for r in "ABC" for c in "123"]


def synthetic_case(cfg: dict[str, Any], seed: int = 7, lead_day: int = 3) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    box = cfg["area"]["nanded"]
    lat = np.round(np.arange(box["south"], box["north"], 0.125), 3)
    lon = np.round(np.arange(box["west"], box["east"], 0.125), 3)
    ny, nx = lat.size, lon.size

    # Climate: gamma-distributed daily rain, 7 years x 31 days x 23 members pooled.
    clim_samples = rng.gamma(shape=0.8, scale=12.0, size=(7 * 31 * 23, ny, nx))
    clim_q = np.quantile(clim_samples, (np.arange(100) + 0.5) / 100, axis=0)

    # Forecast: a synthetic rain system centred in the north-east of the box.
    yy, xx = np.meshgrid(np.linspace(0, 1, ny), np.linspace(0, 1, nx), indexing="ij")
    blob = 160.0 * np.exp(-(((yy - 0.7) ** 2) + ((xx - 0.7) ** 2)) / 0.05)
    members = np.stack([
        np.clip(blob * rng.uniform(0.4, 1.4) + rng.gamma(0.8, 10.0, size=(ny, nx)), 0, None) for _ in range(23)
    ])

    # 3 x 3 grid of demo units.
    mask = (np.minimum(yy * 3, 2.999).astype(int)[::-1] * 3 + np.minimum(xx * 3, 2.999).astype(int)).astype(float)

    efi_field, rows = propose_rain(
        members, clim_q, mask, DEMO_UNITS, [None] * len(DEMO_UNITS), cfg,
        valid_date=(dt.date(2025, 8, 25) + dt.timedelta(days=lead_day)).isoformat(), lead_day=lead_day,
    )
    return {"lat": lat, "lon": lon, "members": members, "efi": efi_field, "mask": mask, "rows": rows, "synthetic": True}
