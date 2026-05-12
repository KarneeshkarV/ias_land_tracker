"""Jharkhand — Jharbhoomi / state land-records portal."""

from ..base import StateConfig


JH = StateConfig(
    code="JH",
    name="Jharkhand",
    cadre_labels=("Jharkhand", "JH"),
    portal_name="Jharkhand Jharbhoomi (Land Records)",
    portal_url="https://jharbhoomi.jharkhand.gov.in/",
    requires_captcha=False,
    search_instructions_template=(
        "1. Open https://jharbhoomi.jharkhand.gov.in/ (or the current NIC alias if "
        "redirected) and choose the public land-record / खतियान / ROR view.\n"
        "2. Select District → Block / Circle → Mauza (village).\n"
        "3. Use name-based lookup if the site exposes it for that mauza; otherwise "
        "use khatiyan/khasra navigation then verify the name column.\n"
        "4. Enter name = \"{full_name}\" as in the Civil List when a name field exists.\n"
        "5. Submit without a captcha on this public path as configured — re-check if "
        "the portal adds captcha/OTP.\n"
        "6. Record khatiyan, plot/khasra, area, owner as printed, mutation chain.\n"
        "7. Disambiguate with DOB + father's name."
    ),
    default_remarks=(
        "Jharbhoomi URLs and flows are updated often; confirm the live path. "
        "Re-verify captcha. Common-name and non-person land-holding caveats apply."
    ),
)
