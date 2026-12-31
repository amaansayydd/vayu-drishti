"""Copy the few files the dashboard needs into dashboard/demo_data/, so it can run where data/ does not exist
(Streamlit Community Cloud). Run after `vayu replay` for each event in EVENTS, `vayu hindcast`, `vayu rain-rule` and `vayu track-record`:

    uv run python dashboard/build_demo_data.py

What goes in, and under which licence:
  replay/   mean rain and EFI over Nanded per run + taluka proposals, derived from NOAA GEFS via dynamical.org (CC BY 4.0)
  obs/      IMD real-time (provisional) gridded rain, cropped to Nanded and 1 Jun – 10 Oct, plus taluka means
  boundaries/  Nanded taluka polygons from OpenStreetMap (ODbL)
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from vayu.config import data_path, load_config  # noqa: E402
from vayu.verify.imd_obs import series_file  # noqa: E402

EVENTS = ["monsoon_2025_aug", "monsoon_2025_sep_gefs", "monsoon_2025_junjul_gefs"]
OUT = Path(__file__).resolve().parent / "demo_data"


def main() -> None:
    cfg = load_config()
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "replay").mkdir(parents=True)
    (OUT / "obs").mkdir()
    (OUT / "boundaries").mkdir()

    b = cfg["area"]["nanded"]
    box = {"latitude": slice(b["south"] - 0.5, b["north"] + 0.5), "longitude": slice(b["west"] - 0.5, b["east"] + 0.5)}
    for event in EVENTS:
        src = data_path(cfg, "outputs") / "replay" / "gefs" / event
        if not (src / "talukas.csv").exists():
            print(f"skipped {event}: no replay on disk")
            continue
        (OUT / "replay" / event).mkdir()
        shutil.copy2(src / "talukas.csv", OUT / "replay" / event / "talukas.csv")
        for f in sorted(src.glob("*.nc")):          # the dashboard draws only these two over Nanded
            with xr.open_dataset(f) as ds:
                ds[["ens_mean", "efi"]].sel(**box).to_netcdf(OUT / "replay" / event / f.name)

    for name in ("hindcast_2021_24.csv", "rain_rule_2021_24.csv", "track_record_2021_26.csv"):      # scores only
        shutil.copy2(data_path(cfg, "outputs") / "hindcast" / name, OUT / name)

    obs = data_path(cfg, "obs")
    shutil.copy2(series_file(obs, 2025), OUT / "obs" / "imd_rain_talukas.csv")
    grid = xr.open_dataset(sorted(obs.glob("imd_rain_realtime_2025-*.nc"))[-1])
    grid = grid.sel(time=slice("2025-06-01", "2025-10-10"), **box)
    grid["rain"] = grid["rain"].astype("float32")
    grid.to_netcdf(OUT / "obs" / "imd_rain_realtime.nc")

    shutil.copy2(data_path(cfg, "boundaries"), OUT / "boundaries" / "nanded_talukas_osm.gpkg")
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"Wrote {OUT} ({size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
