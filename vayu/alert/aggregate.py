"""Aggregate gridded per-member flags to talukas/districts. The 5 km/12 km grid never alerts per cell."""

from __future__ import annotations

import numpy as np


def unit_mask(gdf, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Integer mask (lat, lon) with the row index of the unit in `gdf`, NaN outside. Needs regionmask."""
    import regionmask

    return regionmask.mask_geopandas(gdf, lon, lat).values


def unit_probabilities(member_flags: np.ndarray, mask: np.ndarray, n_units: int, min_cells: int = 1) -> np.ndarray:
    """Fraction of members in which at least `min_cells` cells of each unit are flagged.

    member_flags: boolean (member, lat, lon). mask: (lat, lon) with unit ids 0..n_units-1, NaN elsewhere.
    Returns (n_units,) probabilities.
    """
    flags = np.asarray(member_flags, dtype=bool)
    out = np.zeros(n_units)
    for u in range(n_units):
        cells = mask == u
        if not cells.any():
            out[u] = np.nan
            continue
        counts = flags[:, cells].sum(axis=1)
        out[u] = float((counts >= min_cells).mean())
    return out


def unit_stat(field: np.ndarray, mask: np.ndarray, n_units: int, how: str = "max") -> np.ndarray:
    """Max/mean of a 2-D field (e.g. EFI) inside each unit, for the alert's reason text."""
    fn = {"max": np.nanmax, "mean": np.nanmean}[how]
    out = np.full(n_units, np.nan)
    for u in range(n_units):
        vals = field[mask == u]
        if vals.size and not np.all(np.isnan(vals)):
            out[u] = fn(vals)
    return out
