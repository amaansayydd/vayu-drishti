"""Command line: `vayu <command>` (or `python -m vayu.cli <command>`).

  vayu fetch   --date 2025-08-28 [--dry-run]   TIGGE request(s) for one initialisation date
  vayu event   --name monsoon_2025_aug [--dry-run]   every init date of a configured event
  vayu convert --date 2025-08-28               GRIB -> data/zarr/neps-g_<date>.zarr
  vayu climate-dates --date 2025-08-28         list the archive runs for that date's model climate
  vayu demo-cap                                write a sample CAP 1.2 file from SYNTHETIC data
"""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from zoneinfo import ZoneInfo

from vayu.config import data_path, load_config


def _date(s: str) -> dt.date:
    return dt.date.fromisoformat(s)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="vayu")
    ap.add_argument("--config", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("fetch"); p.add_argument("--date", type=_date, required=True); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("event"); p.add_argument("--name", required=True); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("convert"); p.add_argument("--date", type=_date, required=True)
    p = sub.add_parser("climate-dates"); p.add_argument("--date", type=_date, required=True)
    sub.add_parser("demo-cap")

    a = ap.parse_args(argv)
    cfg = load_config(a.config)

    if a.cmd in ("fetch", "event"):
        from vayu.ingest.tigge import build_requests, fetch

        if a.cmd == "fetch":
            dates = [a.date]
        else:
            start, end = map(_date, cfg["events"][a.name]["init_dates"])
            dates = [start + dt.timedelta(days=k) for k in range((end - start).days + 1)]
        raw = data_path(cfg, "raw")
        for d in dates:
            fetch(build_requests(cfg, d, raw), dry_run=a.dry_run)

    elif a.cmd == "convert":
        from vayu.ingest.grib import grib_to_zarr

        print(grib_to_zarr(data_path(cfg, "raw"), data_path(cfg, "zarr"), a.date,
                           cfg["tigge"]["lagged"]["step_offset_hours"]))

    elif a.cmd == "climate-dates":
        from vayu.climate.model_climate import climate_dates, low_confidence, parse_dates

        c = cfg["tigge"]["climate"]
        dates = climate_dates(a.date, c["years"], c["half_window_days"], parse_dates(c["upgrade_splits"]))
        print(f"{len(dates)} runs; low-confidence: {low_confidence(len(dates))}")
        for d in dates:
            print(d.isoformat())

    elif a.cmd == "demo-cap":
        from vayu.alert.cap import build_alert
        from vayu.alert.reasons import Proposal
        from vayu.demo import synthetic_case

        rows = [r for r in synthetic_case(cfg)["rows"] if r["colour"] != "green"]
        if not rows:
            print("No non-green proposals in the synthetic case."); return 0
        r = rows[0]
        prop = Proposal(**{k: r[k] for k in Proposal.__dataclass_fields__})
        xml = build_alert(prop, cfg["cap"]["sender"], dt.datetime.now(ZoneInfo("Asia/Kolkata")),
                          status=cfg["cap"]["status"], languages=tuple(cfg["cap"]["languages"]),
                          approved_by="DEMO (synthetic data)")
        out = data_path(cfg, "outputs") / "demo_alert_cap12.xml"
        out.write_bytes(xml)
        print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
