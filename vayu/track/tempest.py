"""Thin wrapper around TempestExtremes for rain-system objects (build step 6).

TempestExtremes is a C++ tool from conda-forge (`tempest-extremes`); it is not on PyPI, so use
environment.yml for this step. We run DetectBlobs + StitchBlobs per member on daily rain and
then turn member objects into object probabilities.

Status: skeleton. Thresholds below are starting points, not tuned values.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def available() -> bool:
    return shutil.which("DetectBlobs") is not None and shutil.which("StitchBlobs") is not None


def detect_rain_blobs(
    in_nc: Path,
    out_nc: Path,
    var: str = "rain24",
    threshold_mm: float = 64.5,
    min_area_km2: float = 2000.0,
) -> None:
    """Tag contiguous areas where 24 h rain >= threshold, dropping small blobs."""
    _run([
        "DetectBlobs",
        "--in_data", str(in_nc),
        "--out", str(out_nc),
        "--thresholdcmd", f"{var},>=,{threshold_mm},0",
        "--geofiltercmd", f"area,>=,{min_area_km2}km2",
        "--tagvar", "blob",
        "--latname", "latitude",
        "--lonname", "longitude",
    ])


def stitch_blobs(in_nc: Path, out_nc: Path, min_time: int = 2) -> None:
    """Link blobs through time into persistent rain systems lasting at least `min_time` steps."""
    _run([
        "StitchBlobs",
        "--in", str(in_nc),
        "--out", str(out_nc),
        "--var", "blob",
        "--mintime", str(min_time),
        "--latname", "latitude",
        "--lonname", "longitude",
    ])


def _run(cmd: list[str]) -> None:
    if not available():
        raise RuntimeError("TempestExtremes not found: create the conda env from environment.yml")
    subprocess.run(cmd, check=True)
