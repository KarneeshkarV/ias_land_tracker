"""Karnataka state config (Phase 3 — wired, dormant until --state KA)."""

from ..base import StateConfig


KA = StateConfig(
    code="KA",
    name="Karnataka",
    cadre_labels=("Karnataka", "KA"),
    portal_name="Karnataka Bhoomi (Land Records)",
    portal_url="https://landrecords.karnataka.gov.in/",
    requires_captcha=True,
    search_instructions_template=(
        "1. Open https://landrecords.karnataka.gov.in/.\n"
        "2. Services → 'View RTC and MR' (Record of Rights, Tenancy and Crops).\n"
        "3. Select District → Taluk → Hobli → Village.\n"
        "4. Search by Owner Name → enter Owner Name = \"{full_name}\" "
        "(as printed in the Civil List).\n"
        "5. Solve captcha → submit.\n"
        "6. For each RTC returned, record: Survey no, Khata no, extent (hectare/acre), "
        "owner name as printed, father's name, type of land, mutation history (MR).\n"
        "7. Disambiguate by DOB + father's name; cross-check MR for transfer history."
    ),
    default_remarks=(
        "Common-name risk in Karnataka: validate with father's name and DOB. "
        "Land may be held in spouse / HUF / dependent name — cross-check IPR. "
        "Bhoomi requires district+taluk+hobli+village; iterate Karnataka's 31 districts "
        "if home village is unknown."
    ),
)
