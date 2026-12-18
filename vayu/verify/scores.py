"""Verification scores we promised: POD/FAR, Fractions Skill Score, CRPS (ensemble), Brier."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import uniform_filter


def contingency(forecast: np.ndarray, observed: np.ndarray) -> dict[str, int]:
    f, o = np.asarray(forecast, bool), np.asarray(observed, bool)
    return {
        "hits": int((f & o).sum()),
        "false_alarms": int((f & ~o).sum()),
        "misses": int((~f & o).sum()),
        "correct_negatives": int((~f & ~o).sum()),
    }


def pod_far(forecast: np.ndarray, observed: np.ndarray) -> tuple[float, float]:
    """Probability of detection and false alarm ratio."""
    c = contingency(forecast, observed)
    pod = c["hits"] / (c["hits"] + c["misses"]) if (c["hits"] + c["misses"]) else np.nan
    far = c["false_alarms"] / (c["hits"] + c["false_alarms"]) if (c["hits"] + c["false_alarms"]) else np.nan
    return pod, far


def fss(forecast_binary: np.ndarray, observed_binary: np.ndarray, window: int) -> float:
    """Fractions Skill Score (Roberts & Lean 2008) over a square window of `window` grid cells."""
    pf = uniform_filter(np.asarray(forecast_binary, float), size=window, mode="constant")
    po = uniform_filter(np.asarray(observed_binary, float), size=window, mode="constant")
    mse = np.mean((pf - po) ** 2)
    ref = np.mean(pf**2) + np.mean(po**2)
    return float(1.0 - mse / ref) if ref > 0 else np.nan


def crps_ensemble(members: np.ndarray, obs: np.ndarray) -> np.ndarray:
    """CRPS of an ensemble (axis 0) against observations: E|X - y| - 0.5 E|X - X'|."""
    x = np.asarray(members, float)
    y = np.asarray(obs, float)
    term1 = np.mean(np.abs(x - y[None, ...]), axis=0)
    term2 = 0.5 * np.mean(np.abs(x[:, None, ...] - x[None, :, ...]), axis=(0, 1))
    return term1 - term2


def brier(prob: np.ndarray, observed: np.ndarray) -> float:
    return float(np.nanmean((np.asarray(prob, float) - np.asarray(observed, float)) ** 2))
