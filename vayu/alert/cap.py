"""CAP 1.2 export for forecaster-approved proposals (OASIS Common Alerting Protocol 1.2).

The prototype runs in shadow mode: `status` defaults to "Test" and "Actual" is refused, so nothing
produced here can be mistaken for an official warning. We claim CAP 1.2 *compatibility* only, not
SACHET integration.
"""

from __future__ import annotations

import datetime as dt
import uuid
import xml.etree.ElementTree as ET

from vayu.alert.reasons import HAZARD_NAMES, Proposal, reason

CAP_NS = "urn:oasis:names:tc:emergency:cap:1.2"
ALLOWED_STATUS = {"Test", "Exercise", "Draft"}

SEVERITY = {"yellow": "Moderate", "orange": "Severe", "red": "Extreme"}


def _certainty(prob: float) -> str:
    # CAP: Likely > ~50 %, Possible <= ~50 %.
    return "Likely" if prob > 0.5 else "Possible"


def _cap_time(t: dt.datetime) -> str:
    # CAP requires an explicit offset and no fractional seconds, e.g. 2025-08-28T09:00:00+05:30.
    return t.replace(microsecond=0).isoformat()


def build_alert(
    proposal: Proposal,
    sender: str,
    sent: dt.datetime,
    status: str = "Test",
    languages: tuple[str, ...] = ("en-IN", "mr-IN"),
    polygon: str | None = None,
    approved_by: str | None = None,
) -> bytes:
    """One CAP alert with an <info> block per language. `polygon` is 'lat,lon lat,lon ...' (closed)."""
    if status not in ALLOWED_STATUS:
        raise ValueError(f"status must be one of {sorted(ALLOWED_STATUS)} in the prototype, got {status!r}")
    if proposal.colour == "green" or proposal.category is None:
        raise ValueError("Green proposals are not exported as CAP alerts")
    if sent.tzinfo is None:
        raise ValueError("`sent` must be timezone-aware")

    ET.register_namespace("", CAP_NS)
    q = lambda tag: f"{{{CAP_NS}}}{tag}"  # noqa: E731
    alert = ET.Element(q("alert"))
    for tag, text in [
        ("identifier", f"vayu-drishti-{uuid.uuid4()}"),
        ("sender", sender),
        ("sent", _cap_time(sent)),
        ("status", status),
        ("msgType", "Alert"),
        ("scope", "Restricted"),
        ("restriction", "Shadow-mode prototype output for review only; not an official IMD warning."),
    ]:
        ET.SubElement(alert, q(tag)).text = text
    if approved_by:
        ET.SubElement(alert, q("note")).text = f"Reviewed and approved by: {approved_by}"

    prob = proposal.members_hit / proposal.members_total
    for lang in languages:
        short = lang.split("-")[0]
        info = ET.SubElement(alert, q("info"))
        ET.SubElement(info, q("language")).text = lang
        ET.SubElement(info, q("category")).text = "Met"
        ET.SubElement(info, q("event")).text = HAZARD_NAMES[short][proposal.category]
        ET.SubElement(info, q("urgency")).text = "Future"
        ET.SubElement(info, q("severity")).text = SEVERITY[proposal.colour]
        ET.SubElement(info, q("certainty")).text = _certainty(prob)
        ET.SubElement(info, q("senderName")).text = "VAYU-DRISHTI prototype (team Vimarsha)"
        ET.SubElement(info, q("headline")).text = f"{proposal.colour.upper()} – {proposal.unit} – {proposal.valid_date}"
        ET.SubElement(info, q("description")).text = reason(proposal, short)
        param = ET.SubElement(info, q("parameter"))
        ET.SubElement(param, q("valueName")).text = "IMD_COLOUR"
        ET.SubElement(param, q("value")).text = proposal.colour
        param = ET.SubElement(info, q("parameter"))
        ET.SubElement(param, q("valueName")).text = "MEMBER_PROBABILITY"
        ET.SubElement(param, q("value")).text = f"{prob:.2f}"
        area = ET.SubElement(info, q("area"))
        ET.SubElement(area, q("areaDesc")).text = proposal.unit_mr if (short == "mr" and proposal.unit_mr) else proposal.unit
        if polygon:
            ET.SubElement(area, q("polygon")).text = polygon

    return ET.tostring(alert, encoding="utf-8", xml_declaration=True)
