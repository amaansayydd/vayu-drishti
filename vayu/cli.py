"""Command line: `vayu <command>` (or `python -m vayu.cli <command>`).

  vayu fetch   --date 2025-09-19 [--dry-run]   ECDS TIGGE request(s) for one 00 UTC initialisation date
  vayu event   --name monsoon_2025_sep [--dry-run]   every init date of a configured event (batched per month)
  vayu climate --date 2025-09-19 [--dry-run] [--source gefs]   fetch the model-climate runs for that date
  vayu event   --name monsoon_2025_aug         GEFS events (source: gefs) download straight to Zarr
  vayu inspect --file data/raw/ncmrwf/00/tp/2025-09_d19-19_pf.grib   members / grid / steps of a downloaded file
  vayu convert --date 2025-09-19               GRIB -> data/zarr/ncmrwf/<date>.zarr
  vayu climate-dates --date 2025-09-19         list the archive runs for that date's model climate
  vayu boundaries                              build + validate Nanded taluka polygons from OpenStreetMap
  vayu obs-rain --start 2025-06-01 --end 2025-09-30   IMD real-time (provisional) rain + per-taluka series
  vayu obs-years                               IMD final yearly rain, 2021-2024, per taluka (~100 MB)
  vayu replay --event monsoon_2025_aug         EFI/SOT + taluka proposals for every run, checked against IMD
  vayu corrected-mm                            bias-corrected mm rule vs the EFI on every GEFS replay
  vayu hindcast                                EFI vs millimetre rules on the 2021-2024 monsoons, own year held out
  vayu rain-rule                               choose + test the rain cut-offs behind the colours, own year held out
  vayu season-test --event monsoon_2026_gefs   score a season with the colour rules left as they are
  vayu track-record                            success rates over all seasons scored so far
  vayu live                                    newest GEFS run: 10-day taluka outlook, saved for later scoring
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


def _climate_dates_for(a, cfg, c) -> list[dt.date]:
    """Model-climate init dates for --date, or the union over all init dates of --event."""
    from vayu.climate.model_climate import climate_dates, parse_dates

    if a.date:
        targets = [a.date]
    else:
        start, end = map(_date, cfg["events"][a.event]["init_dates"])
        targets = [start + dt.timedelta(days=k) for k in range((end - start).days + 1)]
    out: set[dt.date] = set()
    for t in targets:
        out.update(climate_dates(t, c["years"], c["half_window_days"], parse_dates(c["upgrade_splits"])))
    return sorted(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="vayu")
    ap.add_argument("--config", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("fetch"); p.add_argument("--date", type=_date, required=True); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("event"); p.add_argument("--name", required=True); p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("climate"); p.add_argument("--dry-run", action="store_true")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--date", type=_date, help="one forecast init date to build the climate for")
    g.add_argument("--event", help="every init date of a configured event (union of their climate windows)")
    p.add_argument("--source", default=None, help="ncmrwf (default, TIGGE) or gefs")
    p = sub.add_parser("inspect"); p.add_argument("--file", required=True)
    p = sub.add_parser("convert"); p.add_argument("--date", type=_date, required=True)
    p = sub.add_parser("climate-dates"); p.add_argument("--date", type=_date, required=True)
    sub.add_parser("boundaries")
    p = sub.add_parser("obs-rain"); p.add_argument("--start", required=True); p.add_argument("--end", required=True)
    p = sub.add_parser("replay"); p.add_argument("--event", required=True); p.add_argument("--jobs", type=int, default=4)
    sub.add_parser("obs-years")
    sub.add_parser("hindcast")
    sub.add_parser("rain-rule")
    p = sub.add_parser("season-test"); p.add_argument("--event", default="monsoon_2026_gefs")
    sub.add_parser("track-record")
    sub.add_parser("live")
    p = sub.add_parser("corrected-mm"); p.add_argument("--fit", choices=["climate", "window", "august"], default="climate")
    sub.add_parser("demo-cap")

    a = ap.parse_args(argv)
    cfg = load_config(a.config)

    gefs_event = a.cmd == "event" and cfg["events"][a.name].get("source") == "gefs"
    gefs_climate = a.cmd == "climate" and a.source == "gefs"
    if gefs_event or gefs_climate:
        if gefs_event:
            start, end = map(_date, cfg["events"][a.name]["init_dates"])
            dates = [start + dt.timedelta(days=k) for k in range((end - start).days + 1)]
        else:
            from vayu.climate.model_climate import climate_dates, parse_dates

            dates = _climate_dates_for(a, cfg, cfg["gefs"]["climate"])
        print(f"GEFS: {len(dates)} init date(s), {dates[0]} .. {dates[-1]}")
        if a.dry_run:
            return 0
        from vayu.ingest.gefs import download_many

        failed = download_many(cfg, dates, data_path(cfg, "zarr"), log=lambda m: print(m, flush=True))
        if failed:
            print(f"{len(failed)} date(s) failed: {', '.join(d.isoformat() for d in failed)}. "
                  "Run the same command again to retry them; finished dates are skipped.")
            return 1
        print("All dates downloaded.")
        return 0

    if a.cmd in ("fetch", "event", "climate"):
        from vayu.ingest.tigge import build_requests, fetch, in_gaps

        if a.cmd == "fetch":
            dates = [a.date]
        elif a.cmd == "climate":
            from vayu.climate.model_climate import climate_dates, parse_dates

            dates = _climate_dates_for(a, cfg, cfg["tigge"]["climate"])
        else:
            ev = cfg["events"][a.name]
            if ev.get("source", cfg["tigge"]["origin"]) != cfg["tigge"]["origin"]:
                print(f"Event {a.name} needs source '{ev['source']}', which is not built yet "
                      f"({cfg['tigge']['origin']} has no data for these dates).")
                return 1
            start, end = map(_date, ev["init_dates"])
            dates = [start + dt.timedelta(days=k) for k in range((end - start).days + 1)]
        gaps = cfg["tigge"].get("known_gaps", {}).get(cfg["tigge"]["origin"], [])
        skipped = [d for d in dates if in_gaps(d, gaps)]
        if skipped:
            print(f"Skipping {len(skipped)} date(s) in known {cfg['tigge']['origin']} data gaps: "
                  f"{skipped[0]} .. {skipped[-1]}")
        reqs = build_requests(cfg, dates, data_path(cfg, "raw"))
        print(f"{len(reqs)} request(s) for {len(dates) - len(skipped)} init date(s)")
        fetch(reqs, dry_run=a.dry_run)

    elif a.cmd == "inspect":
        from pathlib import Path

        from vayu.ingest.grib import inspect

        print(inspect(Path(a.file)))

    elif a.cmd == "convert":
        from vayu.ingest.grib import grib_to_zarr

        print(grib_to_zarr(data_path(cfg, "raw"), data_path(cfg, "zarr"), a.date, cfg["tigge"]["origin"],
                           cfg["tigge"]["lagged"]["step_offset_hours"]))

    elif a.cmd == "climate-dates":
        from vayu.climate.model_climate import climate_dates, low_confidence, parse_dates

        c = cfg["tigge"]["climate"]
        dates = climate_dates(a.date, c["years"], c["half_window_days"], parse_dates(c["upgrade_splits"]))
        print(f"{len(dates)} runs; low-confidence: {low_confidence(len(dates))}")
        for d in dates:
            print(d.isoformat())

    elif a.cmd == "boundaries":
        import json

        from vayu.boundaries import build, validate, write

        out = data_path(cfg, "boundaries")
        talukas, district = build(cfg, out.parent / "osm_cache")
        report = validate(talukas, district, cfg["boundaries"]["osm"]["official_talukas"])
        write(talukas, district, out)
        print(talukas[["name", "name_osm", "name_mr", "area_km2", "osm_id"]].to_string(index=False))
        print(json.dumps(report, ensure_ascii=False, indent=2))
        print(f"wrote {out}")

    elif a.cmd == "obs-rain":
        from vayu.boundaries import load
        from vayu.verify.imd_obs import build as build_obs, taluka_series

        obs_dir = data_path(cfg, "obs")
        res = build_obs(cfg, a.start, a.end, obs_dir)
        print(f"IMD real-time rain: {res['days_ok']} day(s) downloaded, {len(res['days_missing'])} missing"
              + (f": {', '.join(res['days_missing'])}" if res["days_missing"] else ""))
        print(f"wrote {res['netcdf']}  (PROVISIONAL data)")
        bpath = data_path(cfg, "boundaries")
        if bpath.exists():
            df = taluka_series(res["rain"], load(bpath))
            csv = obs_dir / f"imd_rain_talukas_{a.start}_{a.end}.csv"
            df.to_csv(csv, index=False)
            print(f"wrote {csv}")
        else:
            print("Taluka series skipped: run `vayu boundaries` first.")

    elif a.cmd == "replay":
        import pandas as pd

        from vayu.boundaries import load
        from vayu.replay import best_day_shift, replay_event

        bpath = data_path(cfg, "boundaries")
        if not bpath.exists():
            print("Run `vayu boundaries` first."); return 1
        csv = replay_event(cfg, a.event, data_path(cfg, "zarr"), data_path(cfg, "outputs"), load(bpath),
                           log=lambda m: print(m, flush=True), jobs=a.jobs)
        print(f"wrote {csv}")
        from vayu.verify.imd_obs import series_file

        year = int(cfg["events"][a.event]["init_dates"][0][:4])      # 2021-24: IMD's final data, else real-time
        obs = data_path(cfg, "obs")
        imd = sorted(obs.glob("imd_final_talukas_*.csv")) if year < 2025 else [f for f in [series_file(obs, year)] if f]
        if imd:
            r = best_day_shift(pd.read_csv(csv), pd.read_csv(imd[-1]))
            print("Day-1 forecast vs IMD taluka rain, correlation by IMD date shift: "
                  + ", ".join(f"{k:+d} d: {v:.2f}" for k, v in r.items()))

    elif a.cmd == "obs-years":
        from vayu.boundaries import load
        from vayu.verify.imd_obs import build_years

        out = build_years(cfg, cfg["gefs"]["climate"]["years"], data_path(cfg, "obs"), load(data_path(cfg, "boundaries")))
        print(f"wrote {out}  (IMD final data; stays in data/, never commit it)")

    elif a.cmd == "hindcast":
        import pandas as pd

        from vayu.boundaries import load
        from vayu.verify.hindcast import run

        missing = [e for e in cfg["hindcast"]["events"]
                   if not (data_path(cfg, "outputs") / "replay" / "gefs" / e / "talukas.csv").exists()]
        final = sorted(data_path(cfg, "obs").glob("imd_final_talukas_*.csv"))
        if missing or not final:
            print("Run first: " + ", ".join(([] if final else ["vayu obs-years"])
                                            + [f"vayu replay --event {e}" for e in missing])); return 1
        r = run(cfg, data_path(cfg, "zarr"), data_path(cfg, "outputs"), pd.read_csv(final[-1]),
                load(data_path(cfg, "boundaries")))
        out = data_path(cfg, "outputs") / "hindcast"; out.mkdir(parents=True, exist_ok=True)
        r["tables"]["Same, day 1, by year"].to_csv(out / "hindcast_2021_24.csv", index=False)   # shown on the dashboard
        for name, table in r["tables"].items():
            print(f"\n{name}"); print(table.round(2).to_string(index=False))
        print("\nDifferences, day 1, 95 % interval from 5-day blocks:")
        for name, (d, lo, hi) in r["differences"].items():
            print(f"  {name}: {d:+.3f} ({lo:+.3f} to {hi:+.3f})")

    elif a.cmd == "rain-rule":
        import pandas as pd

        from vayu.boundaries import load
        from vayu.verify.rain_rule import run

        final = sorted(data_path(cfg, "obs").glob("imd_final_talukas_*.csv"))
        if not final:
            print("Run `vayu obs-years` first."); return 1
        r = run(cfg, data_path(cfg, "zarr") / "gefs", pd.read_csv(final[-1]), load(data_path(cfg, "boundaries")))
        print("Cut-offs (mm of GEFS mean rain); per year = learned from the other three (yellow, orange):")
        for lead, f in r["fits"].items():
            print(f"  day {lead}: {f}")
        print("\nEach year held out:"); print(r["scores"].round(2).to_string(index=False))
        out = data_path(cfg, "outputs") / "hindcast"; out.mkdir(parents=True, exist_ok=True)
        r["scores"].to_csv(out / "rain_rule_2021_24.csv", index=False)      # shown on the dashboard

    elif a.cmd == "season-test":
        import pandas as pd

        from vayu.verify.imd_obs import series_file
        from vayu.verify.season_test import score_season

        csv = data_path(cfg, "outputs") / "replay" / "gefs" / a.event / "talukas.csv"
        obs = series_file(data_path(cfg, "obs"), int(cfg["events"][a.event]["init_dates"][0][:4]))
        if not csv.exists() or obs is None:
            print(f"Run `vayu obs-rain` and `vayu replay --event {a.event}` first."); return 1
        r = score_season(cfg, pd.read_csv(csv), pd.read_csv(obs))
        out = data_path(cfg, "outputs") / "season_test" / a.event
        out.mkdir(parents=True, exist_ok=True)
        print(f"{r['forecasts']} taluka forecasts scored, {r['left_out']} left out (IMD data missing)")
        for name in ("talukas", "by_month", "district", "colours", "auc", "intervals"):
            print(f"\n{name}"); print(r[name].round(3).to_string(index=False))
            r[name].to_csv(out / f"{name}.csv", index=False)

    elif a.cmd == "track-record":
        from vayu.verify.track_record import SUMS, build, came_true

        df = build(cfg)
        out = data_path(cfg, "outputs") / "hindcast" / "track_record_2021_26.csv"
        df.to_csv(out, index=False)
        print(df[df["lead_day"] <= 3].to_string(index=False))
        print("\nAll seasons"); print(df.groupby(["lead_day", "rule"])[SUMS[:4]].sum().head(6).to_string())
        print("\ncame_true for configs/maharashtra.yaml:", came_true(df)); print(f"wrote {out}")

    elif a.cmd == "live":
        from vayu.boundaries import load
        from vayu.live import day_window, fetch, first_full_day, save

        fields, rows = fetch(cfg, load(data_path(cfg, "boundaries")))
        init = _date(fields.attrs["init_date"])
        print(f"GEFS run {init} 00 UTC, {fields.attrs['members']} members. Mean forecast rain (mm) by day the 24 h starts:")
        print(rows.pivot(index="unit", columns="valid_date", values="ens_mean_mm").round(0).astype(int)
              .rename(columns=lambda c: c[5:]).to_string())
        warned = rows[rows["colour"] != "green"]
        print("\n".join(warned["reason_en"]) if len(warned) else "No warning proposed for any taluka.")
        d = first_full_day(init, dt.datetime.now(dt.timezone.utc))
        print(f"First full day still ahead: day {d}, from {day_window(init, d)[0]:%d %b %H:%M} IST.")
        print(f"wrote {save(fields, rows, data_path(cfg, 'outputs'))}")

    elif a.cmd == "corrected-mm":
        import pandas as pd

        from vayu.boundaries import load
        from vayu.verify.corrected_mm import run
        from vayu.verify.imd_obs import series_file

        imd = pd.read_csv(series_file(data_path(cfg, "obs"), 2025))
        final = sorted(data_path(cfg, "obs").glob("imd_final_talukas_*.csv"))
        if a.fit != "august" and not final:
            print("Run `vayu obs-years` first."); return 1
        r = run(cfg, data_path(cfg, "zarr"), data_path(cfg, "outputs"), imd, load(data_path(cfg, "boundaries")),
                a.fit, pd.read_csv(final[-1]) if final else None)
        print("Raw GEFS mm that stands for 64.5 mm, by lead day:")
        for e, eq in r["equivalents"].items():
            print(f"  {e}: " + ", ".join(f"day {k}: {v:.1f}" for k, v in eq.items()))
        print(f"Matched-warnings cut-off: {r['cutoff']:.3f} of members")
        cols = ["event", "rule", "lead_day", "heavy_taluka_days", "detected", "flags", "false", "CSI"]
        print(r["scores"][cols].round(2).to_string(index=False))
        print("AUC (0.5 = chance):"); print(r["auc"].round(2).to_string(index=False))
        for label, x in r["pooled"].items():
            d, lo, hi = x["difference"]
            print(f"Day 1, {label}: " + ", ".join(f"{k} {v:.2f}" for k, v in x["auc"].items())
                  + f"; EFI minus corrected mm {d:+.2f} (95 % interval {lo:+.2f} to {hi:+.2f})")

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
