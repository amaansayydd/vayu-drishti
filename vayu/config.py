"""Load the YAML config and resolve paths relative to the repo root."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = REPO_ROOT / "configs" / "maharashtra.yaml"


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    with open(path or DEFAULT_CONFIG) as f:
        cfg = yaml.safe_load(f)
    return cfg


def data_path(cfg: dict[str, Any], key: str) -> Path:
    """Absolute path for an entry under `paths:`; creates directories as needed."""
    p = REPO_ROOT / cfg["paths"][key]
    (p.parent if p.suffix else p).mkdir(parents=True, exist_ok=True)
    return p


def area_string(cfg: dict[str, Any], name: str = "maharashtra") -> str:
    """MARS-style area 'N/W/S/E'."""
    a = cfg["area"][name]
    return f"{a['north']}/{a['west']}/{a['south']}/{a['east']}"
