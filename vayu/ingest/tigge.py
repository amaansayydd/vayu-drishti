"""Build and send TIGGE requests for NCMRWF NEPS-G, cropped to Maharashtra on the server.

Needs an ECMWF account, the TIGGE licence accepted, and ~/.ecmwfapirc (see README). Requests are
queued at ECMWF and can take minutes to hours.

UNVERIFIED (check in the TIGGE MARS catalogue before bulk downloads):
- NCMRWF's origin code ("dems"), member numbering, and whether lagged 12 UTC members are archived.
- That precipitation and 2 m max temperature exist for the 2025 monsoon dates and 2018-2024.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

from vayu.config import area_string


def shift_steps(steps: str, hours: int) -> str:
    """Shift a MARS step range like '0/to/240/by/6' by `hours`."""
    parts = steps.split("/")
    if len(parts) == 5 and parts[1] == "to" and parts[3] == "by":
        return f"{int(parts[0]) + hours}/to/{int(parts[2]) + hours}/by/{parts[4]}"
    return "/".join(str(int(s) + hours) for s in parts)


def build_requests(cfg: dict[str, Any], init_date: dt.date, out_dir: Path) -> list[dict[str, Any]]:
    """One request per (param, member type). Returns MARS request dicts including 'target'."""
    t = cfg["tigge"]
    base = {
        "class": "ti",
        "dataset": "tigge",
        "expver": "prod",
        "origin": t["origin"],
        "levtype": "sfc",
        "grid": t["grid"],
        "area": area_string(cfg, "maharashtra"),
    }
    reqs: list[dict[str, Any]] = []
    ds = init_date.isoformat()
    for name, p in t["params"].items():
        common = {**base, "param": p["code"]}
        reqs.append({**common, "type": "cf", "date": ds, "time": t["init_time"], "step": p["steps"],
                     "target": str(out_dir / f"{ds}_00_cf_{name}.grib")})
        reqs.append({**common, "type": "pf", "number": t["perturbed_numbers"], "date": ds, "time": t["init_time"],
                     "step": p["steps"], "target": str(out_dir / f"{ds}_00_pf_{name}.grib")})
        lag = t.get("lagged", {})
        if lag.get("enabled"):
            prev = (init_date - dt.timedelta(days=1)).isoformat()
            reqs.append({**common, "type": "pf", "number": t["perturbed_numbers"], "date": prev, "time": lag["time"],
                         "step": shift_steps(p["steps"], int(lag["step_offset_hours"])),
                         "target": str(out_dir / f"{ds}_lag12_pf_{name}.grib")})
    return reqs


def fetch(requests: list[dict[str, Any]], dry_run: bool = False, overwrite: bool = False) -> list[Path]:
    """Send requests to ECMWF. With dry_run, only print them."""
    done: list[Path] = []
    server = None
    for r in requests:
        target = Path(r["target"])
        if target.exists() and not overwrite:
            print(f"skip (exists): {target.name}")
            done.append(target)
            continue
        if dry_run:
            print({k: v for k, v in r.items()})
            continue
        if server is None:
            from ecmwfapi import ECMWFDataServer  # imported lazily: needs ~/.ecmwfapirc

            server = ECMWFDataServer()
        target.parent.mkdir(parents=True, exist_ok=True)
        server.retrieve(r)
        done.append(target)
    return done
