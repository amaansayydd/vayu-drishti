"""Rainfall sharpening baselines (CPU) and the hard rain-conservation constraint.

Laptop plan: bicubic + conservation is the baseline every learned downscaler must beat. The same
`conserve` step is the hard constraint layer for the optional small U-Net (Harder et al. 2023 style,
multiplicative renormalisation): each coarse cell's fine-scale mean equals its coarse value, and rain
stays non-negative, so the model can move rain inside a cell but cannot create or remove it.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import zoom


def bicubic(coarse: np.ndarray, factor: int) -> np.ndarray:
    """Upsample the last two axes by an integer factor with cubic splines, clipped at zero."""
    zf = (1,) * (coarse.ndim - 2) + (factor, factor)
    return np.clip(zoom(np.asarray(coarse, dtype=float), zf, order=3), 0.0, None)


def block_mean(fine: np.ndarray, factor: int) -> np.ndarray:
    *lead, h, w = fine.shape
    return fine.reshape(*lead, h // factor, factor, w // factor, factor).mean(axis=(-3, -1))


def conserve(fine: np.ndarray, coarse: np.ndarray, factor: int, eps: float = 1e-12) -> np.ndarray:
    """Rescale each factor x factor block so its mean equals the coarse value (and stays >= 0).

    Blocks whose fine field is all zero but whose coarse value is positive are filled uniformly.
    """
    fine = np.clip(np.asarray(fine, dtype=float), 0.0, None)
    coarse = np.clip(np.asarray(coarse, dtype=float), 0.0, None)
    bm = block_mean(fine, factor)
    up = lambda a: np.repeat(np.repeat(a, factor, axis=-2), factor, axis=-1)  # noqa: E731
    scale = np.where(bm > eps, coarse / np.maximum(bm, eps), 0.0)
    out = fine * up(scale)
    empty = (bm <= eps) & (coarse > 0)
    return np.where(up(empty), up(coarse), out)


def conservation_error(fine: np.ndarray, coarse: np.ndarray, factor: int) -> float:
    """Max absolute difference between block means and the coarse field (the live check for the demo)."""
    return float(np.nanmax(np.abs(block_mean(fine, factor) - coarse)))
