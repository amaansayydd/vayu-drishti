# VAYU-DRISHTI (Seva First, Maharashtra prototype)

Post-processing layer on NCMRWF's NEPS-G 23-member ensemble: flags unusual weather against the
model's own climate (EFI/SOT), proposes IMD colours per taluka with reasons in English and Marathi,
and exports forecaster-approved alerts as CAP 1.2. Plan and design: [KICKOFF.md](KICKOFF.md).

## Setup (laptop, no GPU)

```bash
uv sync --extra dev
uv run pytest
uv run streamlit run dashboard/app.py      # synthetic data until real replays exist
```

Need TempestExtremes (rain-system tracking)? Use conda/micromamba instead: see `environment.yml`.

## Data accounts (each teammate creates their own)

| What | Sign up | Then |
|---|---|---|
| TIGGE (NEPS-G forecasts) | ECMWF account, accept the TIGGE licence | put your key in `~/.ecmwfapirc` (from your ECMWF API key page) |
| ERA5 | Copernicus CDS account, accept the ERA5 licence | `~/.cdsapirc` |
| IMERG | NASA Earthdata login | `~/.netrc` |
| IMDAA | NCMRWF RDS portal registration | manual download |

Never commit credentials or anything under `data/` (research-licensed, non-commercial).

## First real run

```bash
uv run vayu fetch --date 2025-08-28 --dry-run   # print the TIGGE requests first
uv run vayu fetch --date 2025-08-28             # queue at ECMWF; can take a while
uv run vayu convert --date 2025-08-28           # GRIB -> data/zarr/neps-g_2025-08-28.zarr
uv run vayu climate-dates --date 2025-08-28     # which archive runs the model climate needs
uv run vayu demo-cap                            # sample CAP 1.2 file (synthetic)
```

Before bulk downloads, confirm in the TIGGE MARS catalogue that NCMRWF (`origin=dems`) has `tp`
and `mx2t6` for these dates, and how its perturbed and lagged members are numbered (all marked
UNVERIFIED in `configs/maharashtra.yaml`).

## Layout

```
configs/      area, events, TIGGE params, IMD thresholds, colour rules
vayu/ingest   TIGGE requests, GRIB -> Zarr (daily rain24, tmax per member)
vayu/climate  model-climate date windows and quantiles
vayu/detect   EFI, SOT
vayu/track    TempestExtremes wrapper (step 6)
vayu/sharpen  bicubic + hard rain conservation (U-Net later)
vayu/alert    IMD rules, taluka aggregation, EN/MR reasons, CAP 1.2
vayu/verify   POD/FAR, FSS, CRPS, Brier
dashboard/    Streamlit forecaster review
```

## Status

| Piece | State |
|---|---|
| EFI/SOT, climate windows, IMD rain/heat rules, colour proposals, reasons, CAP 1.2, conservation, scores | implemented + unit tests |
| TIGGE fetch, GRIB -> Zarr | written, **not yet run against real TIGGE data** |
| Dashboard | runs on synthetic data |
| Taluka boundaries | not yet downloaded (`data/boundaries/`) |
| TempestExtremes tracking, U-Net downscaler, verification report | to do |
