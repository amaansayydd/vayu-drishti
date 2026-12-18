"""Tiny synthetic TIGGE-like GRIB1 files (tp, mx2t6; control, perturbed, lagged) for converter tests."""
from pathlib import Path

import numpy as np
import eccodes as ec

NI, NJ = 5, 4


def write(path, dates, time_h, members, mtype, param, steps, value_fn):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
      for date in dates:
        for n in members:
            for s in steps:
                h = ec.codes_grib_new_from_samples("regular_ll_sfc_grib1")
                for k, v in [("localDefinitionNumber", 1), ("marsClass", "od"), ("marsType", mtype),
                             ("marsStream", "enfo"), ("experimentVersionNumber", "0001")]:
                    ec.codes_set(h, k, v)
                if mtype == "pf":
                    ec.codes_set(h, "perturbationNumber", n)
                ec.codes_set(h, "numberOfForecastsInEnsemble", 23)
                ec.codes_set(h, "dataDate", int(date.replace("-", "")))
                ec.codes_set(h, "dataTime", time_h * 100)
                ec.codes_set(h, "Ni", NI); ec.codes_set(h, "Nj", NJ)
                ec.codes_set(h, "latitudeOfFirstGridPointInDegrees", 19.0)
                ec.codes_set(h, "longitudeOfFirstGridPointInDegrees", 77.0)
                ec.codes_set(h, "latitudeOfLastGridPointInDegrees", 18.625)
                ec.codes_set(h, "longitudeOfLastGridPointInDegrees", 77.5)
                ec.codes_set(h, "iDirectionIncrementInDegrees", 0.125)
                ec.codes_set(h, "jDirectionIncrementInDegrees", 0.125)
                ec.codes_set(h, "paramId", param)
                if param == 228:
                    ec.codes_set(h, "stepType", "accum"); ec.codes_set(h, "startStep", 0); ec.codes_set(h, "endStep", s)
                else:
                    ec.codes_set(h, "stepType", "max"); ec.codes_set(h, "startStep", s - 6); ec.codes_set(h, "endStep", s)
                ec.codes_set_values(h, np.full(NI * NJ, value_fn(n, s), dtype=float))
                ec.codes_write(h, f)
                ec.codes_release(h)



def make_case(raw: Path, origin: str = "ncmrwf") -> None:
    """Monthly files like vayu.ingest.tigge writes: 00 UTC runs on 19 and 20 Sep 2025, and the
    12 UTC run of 18 and 19 Sep (lagged members), which stops at +240 h like NCMRWF."""
    tp = lambda n, s: 0.001 * s * (1 + 0.01 * n)      # metres; 1 mm/h scaled per member
    tx = lambda n, s: 300.0 + (s % 24) / 6 + 0.1 * n   # K; daily max at step%24 == 18
    d00, d12 = ["2025-09-19", "2025-09-20"], ["2025-09-18", "2025-09-19"]
    # 20 Sep sits in its own file, as if fetched later for another target date.
    f = lambda run, var, days, ft: raw / origin / run / var / f"2025-09_{days}_{ft}.grib"  # noqa: E731
    for days00, days12 in ((d00[:1], d12[:1]), (d00[1:], d12[1:])):
        tag00, tag12 = f"d{days00[0][-2:]}-{days00[-1][-2:]}", f"d{days12[0][-2:]}-{days12[-1][-2:]}"
        write(f("00", "tp", tag00, "cf"), days00, 0, [0], "cf", 228, range(0, 241, 6), tp)
        write(f("00", "tp", tag00, "pf"), days00, 0, range(1, 12), "pf", 228, range(0, 241, 6), tp)
        write(f("12", "tp", tag12, "pf"), days12, 12, range(1, 12), "pf", 228, range(12, 241, 6), tp)
        write(f("00", "mx2t6", tag00, "cf"), days00, 0, [0], "cf", 121, range(6, 241, 6), tx)
        write(f("00", "mx2t6", tag00, "pf"), days00, 0, range(1, 12), "pf", 121, range(6, 241, 6), tx)
        write(f("12", "mx2t6", tag12, "pf"), days12, 12, range(1, 12), "pf", 121, range(18, 241, 6), tx)
