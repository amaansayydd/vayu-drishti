"""Extreme Forecast Index (EFI) and Shift of Tails (SOT) against the model's own climate.

Definitions follow ECMWF (Lalaurette 2003; ECMWF Forecast User Guide):

    EFI = (2/pi) * integral_0^1 (p - F_f(p)) / sqrt(p (1 - p)) dp

where F_f(p) is the fraction of ensemble members below the model-climate quantile Q_c(p).
EFI is +1 when every member exceeds the whole climate, -1 when every member is below it,
and ~0 when the forecast looks like the climate.

    SOT = (Q_f(90) - Q_c(99)) / (Q_c(99) - Q_c(90))

SOT > 0 means at least 10 % of members are beyond the climate's 99th percentile.

All arrays are NumPy; the leading axis is the member (forecast) or quantile (climate) axis,
and any trailing axes (lat, lon, ...) are broadcast.
"""

from __future__ import annotations

import numpy as np

__all__ = ["quantile_levels", "climate_quantiles", "efi", "sot"]


def quantile_levels(n: int = 100) -> np.ndarray:
    """Midpoint probability levels (0.5/n ... 1 - 0.5/n); avoids the integrable singularities at 0 and 1."""
    return (np.arange(n) + 0.5) / n


def climate_quantiles(samples: np.ndarray, n: int = 100) -> np.ndarray:
    """Model-climate quantiles at `quantile_levels(n)` from samples on axis 0 (dates x members pooled)."""
    return np.nanquantile(samples, quantile_levels(n), axis=0)


def efi(ensemble: np.ndarray, clim_q: np.ndarray) -> np.ndarray:
    """EFI from ensemble members (axis 0) and climate quantiles at `quantile_levels(len(clim_q))` (axis 0).

    Returns an array with the trailing (spatial) shape. NaN where the climate is degenerate
    (e.g. every climate quantile equal, as for rain in a dry season).
    """
    ensemble = np.asarray(ensemble, dtype=float)
    clim_q = np.asarray(clim_q, dtype=float)
    n = clim_q.shape[0]
    p = quantile_levels(n).reshape((n,) + (1,) * (clim_q.ndim - 1))
    # F_f(p): fraction of (non-missing) members below each climate quantile -> shape (n, ...).
    # Ties count half (mid-rank). Rain has many exact zeros: with a strict "<", a dry forecast against a
    # climate whose low quantiles are 0 would score F_f = 0 there and look *wetter* than the climate.
    present = ~np.isnan(ensemble)
    n_present = present.sum(axis=0)
    ens, cq = ensemble[None, ...], clim_q[:, None, ...]
    below = (((ens < cq) + 0.5 * (ens == cq)) * present[None, ...]).sum(axis=1) / np.maximum(n_present, 1)
    integrand = (p - below) / np.sqrt(p * (1.0 - p))
    out = (2.0 / np.pi) * integrand.sum(axis=0) / n
    degenerate = np.isclose(clim_q[0], clim_q[-1]) | (n_present == 0)
    return np.where(degenerate, np.nan, out)


def sot(ensemble: np.ndarray, clim_q90: np.ndarray, clim_q99: np.ndarray, fcst_level: float = 0.9) -> np.ndarray:
    """Shift of Tails for the upper tail. NaN where Q_c(99) == Q_c(90)."""
    q_f = np.nanquantile(np.asarray(ensemble, dtype=float), fcst_level, axis=0)
    denom = np.asarray(clim_q99, dtype=float) - np.asarray(clim_q90, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = (q_f - clim_q99) / denom
    return np.where(np.isclose(denom, 0.0), np.nan, out)
