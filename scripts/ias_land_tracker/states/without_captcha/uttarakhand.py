"""Uttarakhand — Bhu Abhilekh / Bhulekh UK (public ROR path)."""

from ..base import StateConfig


UK = StateConfig(
    code="UK",
    name="Uttarakhand",
    cadre_labels=("Uttarakhand", "UK", "U.K."),
    portal_name="Uttarakhand Bhu Abhilekh / Bhulekh UK",
    portal_url="https://bhulekh.uk.gov.in/",
    requires_captcha=False,
    search_instructions_template=(
        "1. Open https://bhulekh.uk.gov.in/ and use the public Record-of-Rights (ROR) flow "
        "(e.g. 'Public ROR' / खसरा–खतौनी).\n"
        "2. Select District → Tehsil → Village.\n"
        "3. Choose search by account holder / owner name (wording on site may vary).\n"
        "4. Enter name = \"{full_name}\" as in the Civil List.\n"
        "5. Submit / Search (no captcha on this public path as configured — "
        "re-check if the portal adds one).\n"
        "6. For each ROR extract: khasra/gata, area, owner as printed, father's name, "
        "mutation references.\n"
        "7. Disambiguate with DOB + father's name; flag weak matches."
    ),
    default_remarks=(
        "Public ROR UX changes; confirm no captcha/OTP on the path you use. "
        "Common-name risk — validate with father's name and DOB. "
        "Land may be in spouse/HUF/dependent name — cross-check IPR. "
        "Scope is district+tehsil+village; iterate districts if village unknown."
    ),
)
