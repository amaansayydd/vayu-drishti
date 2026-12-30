"""Copy the few files the dashboard needs into dashboard/demo_data/, so it can run where data/ does not exist
(Streamlit Community Cloud). Run after `vayu replay` for each event in EVENTS `vayu corrected-mm` and `vayu hindcast`:

    uv run python dashboard/build_demo_data.py

What goes in, and under which licence:
  replay/   EFI over Nanded per run + taluka proposals, derived from NOAA GEFS via dynamical.org (CC BY 4.0)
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
        for name in ("talukas.csv", "corrected_mm.csv"):     # the second comes from `vayu corrected-mm`
            if (src / name).exists():
                shutil.copy2(src / name, OUT / "replay" / event / name)
        for f in sorted(src.glob("*.nc")):          # the dashboard only draws the EFI over Nanded
            with xr.open_dataset(f) as ds:
                ds[["efi"]].sel(**box).to_netcdf(OUT / "replay" / event / f.name)

    hindcast = data_path(cfg, "outputs") / "hindcast" / "hindcast_2021_24.csv"      # counts only, from `vayu hindcast`
    if hindcast.exists():
        shutil.copy2(hindcast, OUT / hindcast.name)

    obs = data_path(cfg, "obs")
    shutil.copy2(sorted(obs.glob("imd_rain_talukas_*.csv"))[-1], OUT / "obs" / "imd_rain_talukas.csv")
    grid = xr.open_dataset(sorted(obs.glob("imd_rain_realtime_*.nc"))[-1])
    grid = grid.sel(time=slice("2025-06-01", "2025-10-10"), **box)
    grid["rain"] = grid["rain"].astype("float32")
    grid.to_netcdf(OUT / "obs" / "imd_rain_realtime.nc")

    shutil.copy2(data_path(cfg, "boundaries"), OUT / "boundaries" / "nanded_talukas_osm.gpkg")
    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"Wrote {OUT} ({size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
