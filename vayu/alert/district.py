"""District summary on top of the taluka proposals.

Why: at 25 km (GEFS) the forecast knows *when* a district will get heavy rain far better than *which*
talukas. In the 2025 replays all 8 day-1 district warnings verified (heavy rain somewhere in Nanded within
±1 day), yet most flagged talukas stayed below 64.5 mm, because the rain fell in patches the model cannot
place. (It also missed 16 of 24 event days, so no warning does not mean no rain. And 2021-24 was much worse:
13 of 36 district warnings came true, see docs/hindcast_2021_24.md.) So when most of the
district is flagged, the summary says "heavy rain likely at a few places" instead of implying every taluka
will get it; when only a few are flagged, it names them.

Fixed templates, no language model. The Marathi wording still needs a native speaker's review.
"""

from __future__ import annotations

from typing import Any

from vayu.alert.reasons import COLOUR_NAMES

COLOURS = ["green", "yellow", "orange", "red"]
WIDE_SHARE = 0.5          # at or above this share of talukas flagged, the location is called uncertain


def district_summary(rows: list[dict[str, Any]], district: str, district_mr: str) -> dict[str, Any]:
    """Summarise one run's taluka proposals for one forecast day.

    rows: dicts with at least unit, unit_mr, colour, valid_date. Returns colour (highest taluka colour),
    n_flagged, n_total, wide (bool), text_en, text_mr.
    """
    flagged = [r for r in rows if r["colour"] != "green"]
    n, n_total = len(flagged), len(rows)
    colour = max((r["colour"] for r in rows), key=COLOURS.index, default="green")
    date = rows[0]["valid_date"] if rows else ""
    wide = n_total > 0 and n / n_total >= WIDE_SHARE
    c_en, c_mr = COLOUR_NAMES["en"][colour], COLOUR_NAMES["mr"][colour]
    if n == 0:
        en = f"{district} district, {date}: no warning proposed."
        mr = f"{district_mr} जिल्हा, {date}: कोणताही इशारा प्रस्तावित नाही."
    elif wide:
        en = (f"{c_en} for {district} district, {date}: heavy rain likely at a few places. The signal covers "
              f"{n} of {n_total} talukas; the forecast cannot pinpoint which ones will get it.")
        mr = (f"{district_mr} जिल्ह्यासाठी {c_mr} इशारा, {date}: काही ठिकाणी मुसळधार पावसाची शक्यता. संकेत "
              f"{n_total} पैकी {n} तालुक्यांवर आहे; नेमक्या कोणत्या तालुक्यांत पाऊस पडेल हे अंदाजावरून सांगता येत नाही.")
    else:
        names_en = ", ".join(r["unit"] for r in flagged)
        names_mr = ", ".join(r.get("unit_mr") or r["unit"] for r in flagged)
        en = f"{c_en} for {district} district, {date}: heavy rain possible in {names_en}."
        mr = f"{district_mr} जिल्ह्यासाठी {c_mr} इशारा, {date}: {names_mr} येथे मुसळधार पावसाची शक्यता."
    return {"colour": colour, "n_flagged": n, "n_total": n_total, "wide": wide, "text_en": en, "text_mr": mr}
