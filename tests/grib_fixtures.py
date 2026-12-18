"""Tiny synthetic TIGGE-like GRIB1 files (tp, mx2t6; control, perturbed, lagged) for converter tests."""
from pathlib import Path

import numpy as np
import eccodes as ec

NI, NJ = 5, 4


def write(path, date, time_h, members, mtype, param, steps, value_fn):
    with open(path, "wb") as f:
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



def make_case(out: Path, d: str = "2025-08-28", prev: str = "2025-08-27") -> None:
    out.mkdir(parents=True, exist_ok=True)
    tp = lambda n, s: 0.001 * s * (1 + 0.01 * n)      # metres; 1 mm/h scaled per member
    tx = lambda n, s: 300.0 + (s % 24) / 6 + 0.1 * n   # K; daily max at step%24 == 18
    write(out / f"{d}_00_cf_tp.grib", d, 0, [0], "cf", 228, range(0, 241, 6), tp)
    write(out / f"{d}_00_pf_tp.grib", d, 0, range(1, 12), "pf", 228, range(0, 241, 6), tp)
    write(out / f"{d}_lag12_pf_tp.grib", prev, 12, range(1, 12), "pf", 228, range(12, 253, 6), tp)
    write(out / f"{d}_00_cf_mx2t6.grib", d, 0, [0], "cf", 121, range(6, 241, 6), tx)
    write(out / f"{d}_00_pf_mx2t6.grib", d, 0, range(1, 12), "pf", 121, range(6, 241, 6), tx)
    write(out / f"{d}_lag12_pf_mx2t6.grib", prev, 12, range(1, 12), "pf", 121, range(18, 253, 6), tx)
