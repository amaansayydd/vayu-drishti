"""Model climate: which archive runs to pool, and the quantiles built from them.

Rules from the design (pitch pack Q&A 11, red-team note):
- Score NEPS-G against NEPS-G's own past forecasts (never ERA5) for the same lead time and season.
- Pool a +/-15-day window around the target calendar date, across the archive years.
- Never use the target year (held out by year), so the event cannot leak into its own climate.
- Split at model upgrades: only pool runs from the same model segment as the target.
- Report the sample size so thin climates can be flagged as low-confidence.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Iterable, Sequence

import numpy as np

from vayu.detect.efi import climate_quantiles


def _segment(d: dt.date, splits: Sequence[dt.date]) -> int:
    return sum(d >= s for s in splits)


def climate_dates(
    target: dt.date,
    years: Iterable[int],
    half_window_days: int = 15,
    upgrade_splits: Sequence[dt.date] = (),
    exclude_target_year: bool = True,
) -> list[dt.date]:
    """Initialisation dates whose runs form the model climate for `target`."""
    splits = sorted(upgrade_splits)
    target_seg = _segment(target, splits)
    out: list[dt.date] = []
    for y in years:
        if exclude_target_year and y == target.year:
            continue
        try:
            centre = target.replace(year=y)
        except ValueError:  # 29 Feb in a non-leap year
            centre = target.replace(year=y, day=28)
        for k in range(-half_window_days, half_window_days + 1):
            d = centre + dt.timedelta(days=k)
            if _segment(d, splits) == target_seg:
                out.append(d)
    return sorted(out)


def low_confidence(n_runs: int, n_members: int = 23, min_samples: int = 500) -> bool:
    """Flag EFI as low-confidence when the pooled sample is small. Threshold is a placeholder to tune."""
    return n_runs * n_members < min_samples


def build_quantiles(runs: Sequence[np.ndarray], n: int = 100) -> tuple[np.ndarray, int]:
    """Pool runs (each shaped member x lat x lon for ONE lead day) and return (quantiles, sample_size)."""
    pooled = np.concatenate([np.asarray(r) for r in runs], axis=0)
    return climate_quantiles(pooled, n), pooled.shape[0]


def parse_dates(values: Iterable[str]) -> list[dt.date]:
    return [dt.date.fromisoformat(v) for v in values]
