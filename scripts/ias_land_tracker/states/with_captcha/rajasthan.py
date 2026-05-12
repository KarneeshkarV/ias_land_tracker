"""Rajasthan state config (Phase 2 — wired, dormant until --state RJ)."""

from ..base import StateConfig


RJ = StateConfig(
    code="RJ",
    name="Rajasthan",
    cadre_labels=("Rajasthan", "RJ"),
    portal_name="Rajasthan Apnakhata (e-Dharti)",
    portal_url="https://apnakhata.raj.nic.in/",
    requires_captcha=True,
    search_instructions_template=(
        "1. Open https://apnakhata.raj.nic.in/Owner_wise/DistrictMap.aspx "
        "(Owner-wise search).\n"
        "2. Click the District on the map (or pick from the dropdown).\n"
        "3. Select Tehsil → Village.\n"
        "4. In the search-type selector, choose 'Name' (नाम से).\n"
        "5. Enter Khatedar Name = \"{full_name}\" (as printed in the Civil List).\n"
        "6. Solve captcha → submit.\n"
        "7. For each result, record: Khata no, Khasra no, area, owner name as printed, "
        "father's name, mutation history.\n"
        "8. Disambiguate by DOB + father's name. If name match is partial, "
        "also try the USN / GSN search modes."
    ),
    default_remarks=(
        "Common-name risk in Rajasthan: validate with father's name and DOB. "
        "Land may be held in spouse / HUF / dependent name — cross-check IPR. "
        "Apnakhata scopes search to district+tehsil+village; iterate Rajasthan's "
        "50 districts if home village is unknown."
    ),
)
