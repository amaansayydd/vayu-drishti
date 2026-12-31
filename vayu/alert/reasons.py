"""Plain-language reasons for each proposal, in English and Marathi.

Fixed templates filled with numbers (no language model), so every sentence is deterministic and
checkable. The Marathi wording should be reviewed by a native speaker before any demo.
"""

from __future__ import annotations

from dataclasses import dataclass

COLOUR_NAMES = {
    "en": {"green": "Green", "yellow": "Yellow", "orange": "Orange", "red": "Red"},
    "mr": {"green": "हिरवा", "yellow": "पिवळा", "orange": "नारंगी", "red": "लाल"},
}

HAZARD_NAMES = {
    "en": {
        "heavy": "heavy rain",
        "very_heavy": "very heavy rain",
        "extremely_heavy": "extremely heavy rain",
        "heatwave": "a heatwave",
        "severe_heatwave": "a severe heatwave",
        "unusual": "rain far above normal for this time of year",
    },
    "mr": {
        "heavy": "मुसळधार पाऊस",
        "very_heavy": "अतिमुसळधार पाऊस",
        "extremely_heavy": "अत्यंत मुसळधार पाऊस",
        "heatwave": "उष्णतेची लाट",
        "severe_heatwave": "तीव्र उष्णतेची लाट",
        "unusual": "या काळासाठी सामान्यपेक्षा खूप जास्त पाऊस",
    },
}


@dataclass
class Proposal:
    unit: str              # taluka or district name
    unit_mr: str | None    # Marathi name, if known
    colour: str
    category: str | None
    members_hit: int
    members_total: int
    valid_date: str        # ISO date
    lead_day: int
    efi: float | None = None
    threshold_text: str | None = None   # e.g. "≥115.6 mm in 24 h"
    rain_mm: float | None = None        # forecast rain amount, when that set the colour (then category is "heavy")
    cutoff_mm: float | None = None      # the amount that sets this colour
    came_true: float | None = None      # share of such proposals followed by heavy rain in 2021-24; None = no track record


UNUSUAL_EFI = 0.5     # ECMWF's usual reading: from about 0.5 the forecast is unusual for the season


def _rain_reason(p: Proposal, colour: str, lang: str) -> str:
    """Colour set by the forecast amount; the EFI only says how unusual that amount is for the season."""
    tenths = round(10 * p.came_true) if p.came_true is not None else None
    unusual = p.efi is not None and p.efi >= UNUSUAL_EFI
    if lang == "mr":
        s = (f"{p.unit_mr or p.unit} साठी {colour} इशाऱ्याचा प्रस्ताव: {p.valid_date} रोजी (अंदाजाचा दिवस {p.lead_day}) "
             f"सरासरी अंदाज {p.rain_mm:.0f} मिमी पाऊस. {p.members_total} पैकी {p.members_hit} अंदाज किमान "
             f"{p.cutoff_mm:.0f} मिमी दाखवतात. हे मॉडेल पाऊस कमी दाखवते.")
        if tenths is not None:
            s += f" 2021–24 मध्ये अशा 10 पैकी सुमारे {tenths} प्रस्तावांनंतर मुसळधार पाऊस झाला."
        else:
            s += " ही मर्यादा जून–सप्टेंबरच्या पावसावरून ठरवली आहे; या काळासाठी तपासलेली नाही."
        if p.efi is not None:
            s += f" या काळासाठी {'असामान्य' if unusual else 'असामान्य नाही'} (EFI {p.efi:.2f})."
        return s
    s = (f"{colour} proposed for {p.unit}: the average forecast is {p.rain_mm:.0f} mm on {p.valid_date} (forecast day "
         f"{p.lead_day}); {p.members_hit} of {p.members_total} forecasts give at least {p.cutoff_mm:.0f} mm. This model "
         f"forecasts too little rain")
    s += f": in 2021–24, heavy rain followed about {tenths} in 10 proposals like this." if tenths is not None else (
        ". The cut-off was learned on June–September rain and is untested at this time of year.")
    if p.efi is not None:
        s += f" {'Unusual' if unusual else 'Not unusual'} for this time of year (EFI {p.efi:.2f})."
    return s


def reason(p: Proposal, lang: str = "en") -> str:
    if p.colour == "green" or p.category is None:
        if lang == "mr":
            return f"{p.unit_mr or p.unit}: {p.valid_date} साठी कोणताही इशारा प्रस्तावित नाही."
        return f"{p.unit}: no warning proposed for {p.valid_date}."
    colour = COLOUR_NAMES[lang][p.colour]
    hazard = HAZARD_NAMES[lang][p.category]
    thr = f" ({p.threshold_text})" if p.threshold_text else ""
    efi = f" EFI {p.efi:.2f}." if p.efi is not None else ""
    if p.rain_mm is not None:
        return _rain_reason(p, colour, lang)
    if p.category == "unusual":   # EFI-based: members compared with the model's own climate, not a fixed mm threshold
        if lang == "mr":
            return (
                f"{p.unit_mr or p.unit} साठी {colour} इशाऱ्याचा प्रस्ताव: {p.valid_date} रोजी "
                f"(अंदाजाचा दिवस {p.lead_day}) {hazard}. {p.members_total} पैकी {p.members_hit} अंदाज "
                f"मॉडेलच्या याच हंगामातील ९०व्या टक्केवारीपेक्षा जास्त.{efi}"
            )
        return (
            f"{colour} proposed for {p.unit}: {hazard} on {p.valid_date} (forecast day {p.lead_day}). "
            f"{p.members_hit} of {p.members_total} forecasts are above the model's own 90th percentile "
            f"for this season.{efi}"
        )
    if lang == "mr":
        return (
            f"{p.unit_mr or p.unit} साठी {colour} इशाऱ्याचा प्रस्ताव: {p.valid_date} रोजी "
            f"(अंदाजाचा दिवस {p.lead_day}) {p.members_total} पैकी {p.members_hit} अंदाजांमध्ये "
            f"{hazard}{thr} दिसतो.{efi}"
        )
    return (
        f"{colour} proposed for {p.unit}: {p.members_hit} of {p.members_total} forecasts show "
        f"{hazard}{thr} on {p.valid_date} (forecast day {p.lead_day}).{efi}"
    )
