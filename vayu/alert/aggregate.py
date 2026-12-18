"""Aggregate gridded per-member flags to talukas/districts. The grid never alerts per cell.

Masks can be either
- 2-D integer (lat, lon) with unit ids 0..n-1 and NaN elsewhere (one unit per cell), or
- 3-D boolean (unit, lat, lon), where a cell may belong to more than one unit.
Use `unit_masks_3d` for real talukas: some (e.g. Ardhapur, ~300 km²) are only one or two forecast
cells wide, so every unit is guaranteed at least the cell under its representative point.
"""

from __future__ import annotations

import numpy as np


def unit_mask(gdf, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Integer mask (lat, lon) with the row index of the unit in `gdf`, NaN outside. Needs regionmask."""
    import regionmask

    return regionmask.mask_geopandas(gdf, lon, lat).values


def unit_masks_3d(gdf, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Boolean (unit, lat, lon): cells whose centre lies in the unit, plus the cell nearest each unit's
    representative point so that no unit is left without cells."""
    import regionmask

    lon, lat = np.asarray(lon), np.asarray(lat)
    m2 = regionmask.mask_geopandas(gdf, lon, lat).values
    out = np.stack([m2 == u for u in range(len(gdf))])
    for u, geom in enumerate(gdf.geometry):
        p = geom.representative_point()
        out[u, int(np.abs(lat - p.y).argmin()), int(np.abs(lon - p.x).argmin())] = True
    return out


def area_weights(gdf, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """(unit, lat, lon) weights = share of each unit's area lying in each grid cell (rows sum to 1).

    For coarse grids such as IMD's 0.25° (~730 km² cells, larger than most talukas), where counting
    cell centres would leave units with zero or one cell. Assumes a regular lat/lon grid; areas use a
    cos(latitude) correction, which is plenty at taluka scale.
    """
    from shapely.geometry import box

    lon, lat = np.asarray(lon, float), np.asarray(lat, float)
    dlon, dlat = abs(lon[1] - lon[0]), abs(lat[1] - lat[0])
    out = np.zeros((len(gdf), lat.size, lon.size))
    for u, geom in enumerate(gdf.geometry):
        w, s, e, n = geom.bounds
        ii = np.where((lat + dlat / 2 > s) & (lat - dlat / 2 < n))[0]
        jj = np.where((lon + dlon / 2 > w) & (lon - dlon / 2 < e))[0]
        for i in ii:
            for j in jj:
                cell = box(lon[j] - dlon / 2, lat[i] - dlat / 2, lon[j] + dlon / 2, lat[i] + dlat / 2)
                a = geom.intersection(cell).area
                if a > 0:
                    out[u, i, j] = a * np.cos(np.deg2rad(lat[i]))
        total = out[u].sum()
        if total > 0:
            out[u] /= total
    return out


def _cells(mask: np.ndarray, u: int) -> np.ndarray:
    return mask[u] if mask.ndim == 3 else (mask == u)


def unit_probabilities(member_flags: np.ndarray, mask: np.ndarray, n_units: int, min_cells: int = 1) -> np.ndarray:
    """Fraction of members in which at least `min_cells` cells of each unit are flagged.

    member_flags: boolean (member, lat, lon). Returns (n_units,) probabilities (NaN for empty units).
    """
    flags = np.asarray(member_flags, dtype=bool)
    out = np.zeros(n_units)
    for u in range(n_units):
        cells = _cells(mask, u)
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
        vals = field[_cells(mask, u)]
        if vals.size and not np.all(np.isnan(vals)):
            out[u] = fn(vals)
    return out
