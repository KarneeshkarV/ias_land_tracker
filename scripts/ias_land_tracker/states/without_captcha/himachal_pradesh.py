"""Himachal Pradesh — LRC / HIMBhoomi style computerized land records."""

from ..base import StateConfig


HP = StateConfig(
    code="HP",
    name="Himachal Pradesh",
    cadre_labels=("Himachal Pradesh", "HP", "H.P."),
    portal_name="Himachal Pradesh Land Records (LRC / HIMBhoomi)",
    portal_url="https://lrc.hp.nic.in/",
    requires_captcha=False,
    search_instructions_template=(
        "1. Open the Himachal land-records portal (e.g. https://lrc.hp.nic.in/ or the "
        "district 'View Land Record' e-service linked from the Revenue department) "
        "and pick the public view-land-records / ROR flow.\n"
        "2. Select District → Tehsil / sub-tehsil → Village (labels match the site).\n"
        "3. Use owner / cultivator / account name search if offered; otherwise navigate "
        "by khewat/khasra then cross-check the name column.\n"
        "4. Enter target name = \"{full_name}\" as in the Civil List.\n"
        "5. Submit without a captcha on this path as configured — re-check if the site "
        "adds captcha or OTP.\n"
        "6. Record khasra, khewat, area, owner as printed, mutation history.\n"
        "7. Disambiguate with DOB + father's name."
    ),
    default_remarks=(
        "HP publishes multiple entry URLs (LRC vs district sites); use whichever "
        "matches the officer's district. Re-verify captcha/OTP. "
        "Common-name and spouse/HUF holdings — same cautions as other states."
    ),
)
