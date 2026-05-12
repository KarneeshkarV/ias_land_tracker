"""Uttar Pradesh state config (Phase 1)."""

from ..base import StateConfig


UP = StateConfig(
    code="UP",
    name="Uttar Pradesh",
    cadre_labels=("Uttar Pradesh", "UP", "U.P."),
    portal_name="Uttar Pradesh Bhulekh (UPBhulekh)",
    portal_url="https://upbhulekh.gov.in/",
    requires_captcha=True,
    search_instructions_template=(
        "1. Open https://upbhulekh.gov.in/\n"
        "2. Click 'खतौनी (अधिकार अभिलेख) की नक़ल देखें' / 'View Khatauni'.\n"
        "3. Select District (जनपद) → Tehsil (तहसील) → Village (ग्राम). "
        "If home village is not known, iterate through all 75 UP districts.\n"
        "4. Choose 'खातेदार के नाम द्वारा खोजें' (Search by Khatedar Name).\n"
        "5. Enter Khatedar Name = \"{full_name}\" (as printed in the Civil List).\n"
        "6. Solve captcha → click खोजें / Search.\n"
        "7. For each Khata returned, record: Khasra/Gata no, area (hectare → acre), "
        "owner name as printed, father's name, mutation history.\n"
        "8. Disambiguate by DOB + father's name; flag uncertain matches."
    ),
    default_remarks=(
        "Common-name risk: validate with father's name and DOB. "
        "Land may be held in spouse / HUF / dependent name — cross-check DoPT IPR filings. "
        "UP Bhulekh scopes search to district+tehsil+village; home village not in our data."
    ),
)
