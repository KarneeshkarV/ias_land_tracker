"""Goa — revenue land records / Form I & XIV e-services (citizen-facing)."""

from ..base import StateConfig


GA = StateConfig(
    code="GA",
    name="Goa",
    cadre_labels=("Goa",),
    portal_name="Goa Revenue / Land Records e-services",
    portal_url="https://www.goa.gov.in/department/revenue/",
    requires_captcha=False,
    search_instructions_template=(
        "1. From the Goa Revenue department page, follow links to online land-record / "
        "Form I & XIV or citizen e-services (exact menu text changes).\n"
        "2. Select Taluka / village (or survey unit) per the active form.\n"
        "3. If name search exists, enter Owner / occupant name = \"{full_name}\" "
        "as in the Civil List; otherwise locate the village map/listing and scan "
        "ownership columns.\n"
        "4. Complete the public lookup without a captcha on this path as configured — "
        "re-check if a captcha appears.\n"
        "5. Record survey/sub-division, area, owner as printed, encumbrance/mutation "
        "references available on the form.\n"
        "6. Disambiguate with DOB + father's name."
    ),
    default_remarks=(
        "Goa's citizen portals are reorganized periodically; confirm the live URL. "
        "Re-verify captcha. Small cadre — still validate common names against DOB/father."
    ),
)
