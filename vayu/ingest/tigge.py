"""Build and send TIGGE requests to the ECMWF Data Store (ECDS), cropped to Maharashtra on the server.

The old ecmwf-api-client (Web API) route for TIGGE closed on 27 May 2026; TIGGE is now served by ECDS
(https://ecds.ecmwf.int, dataset "tigge-forecasts") through the CDS-API client (`cdsapi`).

Setup (each teammate):
1. Create an ECMWF/ECDS account and accept the TIGGE licence on the dataset page.
2. Put the ECDS API URL and key in ~/.ecdsapirc (same two-line format as ~/.cdsapirc):
       url: <API URL shown on your ECDS profile page>
       key: <your key>
   We use a separate file so it does not clash with a Copernicus CDS ~/.cdsapirc (ERA5).
   Environment variables ECDS_URL / ECDS_KEY override the file.

Requests are batched per month (recommended: old dates sit on tape) and per variable (their
lead times differ). Files land in data/raw/<origin>/<run>/<variable>/<YYYY-MM>_d<first>-<last>_<cf|pf>.grib,
so requests for different days of the same month never collide.

NCMRWF (origin "ncmrwf") has known 2025 gaps — no August 2025, ~17 May–18 Jun 2025, nothing from
24 Oct 2025 to 30 Sep 2026 — listed in the config's `known_gaps`; dates inside them are skipped.
Licence: NCMRWF and IMD data in TIGGE are CC BY-NC 4.0 (non-commercial, attribute NCMRWF).
"""

from __future__ import annotations

import datetime as dt
import os
from collections import defaultdict
from pathlib import Path
from typing import Any

ECDS_DATASET = "tigge-forecasts"
FTYPE_SHORT = {"control_forecast": "cf", "perturbed_forecast": "pf"}


def lead_hours(start: int, stop: int, every: int = 6) -> list[str]:
    return [str(h) for h in range(start, stop + 1, every)]


def in_gaps(d: dt.date, gaps: list[list[str]]) -> bool:
    return any(dt.date.fromisoformat(a) <= d <= dt.date.fromisoformat(b) for a, b in gaps)


def raw_dir_for(raw_dir: Path, origin: str, run: str, variable: str) -> Path:
    return raw_dir / origin / run / variable


def raw_path(raw_dir: Path, origin: str, run: str, variable: str, year: int, month: int, days: list[int], ftype: str) -> Path:
    tag = f"d{min(days):02d}-{max(days):02d}" + ("" if len(days) == max(days) - min(days) + 1 else f"x{len(days)}")
    return raw_dir_for(raw_dir, origin, run, variable) / f"{year:04d}-{month:02d}_{tag}_{FTYPE_SHORT[ftype]}.grib"


def month_files(raw_dir: Path, origin: str, run: str, variable: str, year: int, month: int, ftype: str) -> list[Path]:
    return sorted(raw_dir_for(raw_dir, origin, run, variable).glob(f"{year:04d}-{month:02d}_*_{FTYPE_SHORT[ftype]}.grib"))


def build_requests(cfg: dict[str, Any], init_dates: list[dt.date], raw_dir: Path) -> list[tuple[Path, dict[str, Any]]]:
    """(target, ECDS request) pairs covering the 00 UTC runs on `init_dates` and, if enabled, the
    previous day's 12 UTC runs used as lagged members. Dates in known data gaps are dropped."""
    t = cfg["tigge"]
    gaps = t.get("known_gaps", {}).get(t["origin"], [])
    dates = sorted(d for d in set(init_dates) if not in_gaps(d, gaps))
    max_lead = int(t["max_lead_hours"])
    a = cfg["area"]["maharashtra"]

    # run label -> (run time, forecast types, {(year, month): [days]}, lead offset)
    runs: dict[str, tuple[str, list[str], dict[tuple[int, int], set[int]], int]] = {
        "00": ("00:00", ["control_forecast", "perturbed_forecast"], defaultdict(set), 0),
    }
    for d in dates:
        runs["00"][2][(d.year, d.month)].add(d.day)
    lag = t.get("lagged", {})
    if lag.get("enabled"):
        runs["12"] = (lag["time"], ["perturbed_forecast"], defaultdict(set), int(lag["step_offset_hours"]))
        for d in dates:
            p = d - dt.timedelta(days=1)
            if not in_gaps(p, gaps):
                runs["12"][2][(p.year, p.month)].add(p.day)

    out: list[tuple[Path, dict[str, Any]]] = []
    for run, (time, ftypes, months, offset) in runs.items():
        for (year, month), days in sorted(months.items()):
            for var, v in t["variables"].items():
                # Lagged runs start `offset` hours earlier, so they need lead times shifted by it,
                # but NCMRWF stops at max_lead hours: the last forecast day gets only the 00 UTC members.
                start = v["first_lead_hour"] + offset
                for ftype in ftypes:
                    req = {
                        "origin": t["origin"],
                        "year": [str(year)],
                        "month": [f"{month:02d}"],
                        "day": [f"{dd:02d}" for dd in sorted(days)],
                        "time": [time],
                        "level_type": t["level_type"],
                        "variable": [v["name"]],
                        "forecast_type": [ftype],
                        "leadtime_hour": lead_hours(start, max_lead),
                        "area": [a["north"], a["west"], a["south"], a["east"]],
                        "data_format": "grib",
                    }
                    out.append((raw_path(raw_dir, t["origin"], run, var, year, month, sorted(days), ftype), req))
    return out


def _client():
    import cdsapi

    url, key = os.environ.get("ECDS_URL"), os.environ.get("ECDS_KEY")
    rc = Path.home() / ".ecdsapirc"
    if (not url or not key) and rc.exists():
        vals = dict(line.split(":", 1) for line in rc.read_text().splitlines() if ":" in line)
        url = url or vals.get("url", "").strip()
        key = key or vals.get("key", "").strip()
    if not url or not key:
        raise RuntimeError("ECDS credentials missing: create ~/.ecdsapirc or set ECDS_URL / ECDS_KEY (see vayu/ingest/tigge.py)")
    return cdsapi.Client(url=url, key=key)


def fetch(requests: list[tuple[Path, dict[str, Any]]], dry_run: bool = False, overwrite: bool = False) -> list[Path]:
    """Send requests to ECDS. With dry_run, only print them."""
    done: list[Path] = []
    client = None
    for target, req in requests:
        if target.exists() and not overwrite:
            print(f"skip (exists): {target}")
            done.append(target)
            continue
        if dry_run:
            print(target, req)
            continue
        if client is None:
            client = _client()
        target.parent.mkdir(parents=True, exist_ok=True)
        client.retrieve(ECDS_DATASET, req, str(target))
        done.append(target)
    return done
