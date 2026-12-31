# Live mode

The newest NOAA GEFS run, turned into colour proposals for Nanded's 16 talukas for the next 10 days. Built 31 December 2026.

- **Dashboard:** sidebar → "Live forecast (newest GEFS run)". Fetching takes 15 to 30 seconds, then the result is kept for 30 minutes.
- **Terminal:** `uv run vayu live` prints the 10-day table and saves the run in `data/outputs/live/<date>/`.

It uses the same colour rule and the same code as the replays ([rain_colour_rule.md](rain_colour_rule.md)). Alerts stay status=Test, and
the page says it is not an official warning.

## When a forecast is ready

GEFS runs start at 00 UTC (05:30 IST). dynamical.org published them between **12:08 and 12:17 IST** on each of the ten days
22–31 December 2026. By then, forecast day 1 (05:30 to 05:30 IST) is nearly 7 hours old.

So in practice **the first full day a live warning can cover is forecast day 2**, and the page opens on it. The score to quote for
live use is day 2's, not day 1's (2021–24, each year held out):

| Forecast day | Caught | Warnings | False |
|---|---|---|---|
| 1 (already under way when published) | 118 of 194 | 307 | 190 (62 %) |
| **2 (first full day ahead)** | **111 of 194** | **276** | **163 (59 %)** |
| 3 | 113 of 194 | 385 | 258 (67 %) |

## Rules it follows

- **Complete runs only.** While a run is being uploaded it has gaps. A run is used only with all 10 days and at least 25 of 31 members;
  otherwise the run before it is used (up to 3 back). If the run is more than 36 hours old, the page says so.
- **Outside June–September, no success rate.** The cut-offs were learned on monsoon runs. A run started in another month still gets
  colours, but the page and the reasons say they are untested then.
- **No internet:** on a laptop the last saved run is shown, with a notice. The hosted app shows an error and offers the replays.

## Checks

- Live code against the stored replays, all 115 runs of June–September 2025 (18,400 taluka-days, 620 warnings): colours, member
  counts, cut-offs, success rates and rain amounts all identical. The 14 August 2025 run was also fetched over the network again: identical.
- Simulated: a half-uploaded run, missing members, no internet, and a wet day through to approval and the CAP file.

## Not there yet

- **No EFI.** It needs about 124 past runs for the time of year. It does not set the colours. For the 2027 monsoon it could be prepared in advance.
- **No live scores.** Runs are saved only when someone opens live mode on a laptop or runs `vayu live`. Scoring them against IMD is still to be built.
- **Nothing is sent and nothing runs by itself.** Someone has to open the page.
- **Not tried on a real wet day.** Built in the dry season: the first run, 31 December 2026, was all green (at most 4 mm).
