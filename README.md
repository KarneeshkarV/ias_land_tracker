# IAS / IPS Land Tracker

Combine IAS + IPS Civil Lists and produce ready-to-use search instructions for officers' state Bhulekh / Record-of-Rights portals.

## Status

**Phase 1 — Uttar Pradesh: complete.**
- 542 UP IAS officers (`data/ias_civil_list_2026.sqlite`, sourced from niyuktionline.upsdc.gov.in)
- 4,539 all-India IPS officers (`data/ips_civil_list_2026.sqlite`, sourced from ips.gov.in)
- 5,081 merged master rows (`data/master_officers.csv`)
- 1,019 UP-cadre officers with portal + search instructions (`data/master_officers_phase1_up.csv`)
- Markdown summary of the first 20 (`data/phase1_up_summary.md`)

Phase 2 (Rajasthan) and Phase 3 (Karnataka) — state configs are wired but require their own per-state IAS extractors (the all-India IAS Civil List on DoPT is gated behind an interactive UI; each state publishes its own cadre list separately).

Additional cadres (Uttarakhand, Himachal Pradesh, Goa, Jharkhand) use `states/without_captcha/` templates for portals configured **without** a captcha step on the documented public lookup path — re-verify before any automation.

## Layout

```
scripts/
  extract_ips_civil_list.py            all-India IPS extractor (existing)
  extract_ias_up_civil_list.py         UP-cadre IAS extractor (niyuktionline)
  build_master.py                      orchestrator CLI
  ias_land_tracker/                    pipeline package — one file per stage
    db.py                              sqlite → list[dict]
    csv_export.py                      DictWriter wrapper
    merge.py                           IAS+IPS → master schema (+ Portal_Captcha_Required)
    enrich.py                          apply StateConfig to master rows
    markdown_report.py                 per-state Markdown table
    states/
      base.py                          StateConfig (includes requires_captcha)
      with_captcha/                    UP, RJ, KA — captcha in operator steps
      without_captcha/                 UK, HP, GA, JH — no captcha in configured steps
      __init__.py                      STATE_REGISTRY, get_state, list_states_by_captcha
```

## Run

```bash
uv run scripts/extract_ips_civil_list.py        # one-time: 4,539 IPS officers
uv run scripts/extract_ias_up_civil_list.py     # one-time: 542 UP IAS officers
uv run scripts/build_master.py --state UP       # produces all Phase 1 UP artifacts
uv run scripts/build_master.py --all-states     # IAS+IPS merge + enrich every registered cadre → combined CSVs
uv run scripts/build_master.py --list-states    # all registered codes + captcha flag
uv run scripts/build_master.py --list-no-captcha
```

## Add a new state

1. Add `scripts/ias_land_tracker/states/with_captcha/<state>.py` **or** `states/without_captcha/<state>.py`, exporting a `StateConfig` (set `requires_captcha` to match the folder).
2. Import the instance in `scripts/ias_land_tracker/states/__init__.py` and add it to `STATE_REGISTRY`.
3. Add a sibling `scripts/extract_ias_<code>_civil_list.py` if the state publishes a separate IAS list (or extend the existing IAS sqlite with another state's rows).
4. Run `uv run scripts/build_master.py --state <CODE>`.

No other pipeline changes are required — `build_master.py` stays state-agnostic.

## Caveats

- All listed portals scope name search to **District → Tehsil/Taluk → Village** (or the state’s equivalent). Civil List rows don't include home village, so instructions are templates the operator parameterizes per district.
- ~1,000 manual searches for UP cadre alone.
- Common-name false positives — disambiguate by father's name + DOB.
- Land in spouse / HUF / dependent name won't surface here; cross-check DoPT IPR filings.
- Many portals use captchas; configs in `without_captcha/` omit that step for the **public** path described — sites can add captcha or OTP anytime. This project does not automate portal scraping.

## Sources

- IPS Civil List 2026: https://ips.gov.in/Empanelment/draftCivilList2026.pdf
- UP IAS Civil List: http://niyuktionline.upsdc.gov.in/civil-list-ias.htm
- UP Bhulekh: https://upbhulekh.gov.in/
- Rajasthan Apnakhata: https://apnakhata.raj.nic.in/
- Karnataka Bhoomi: https://landrecords.karnataka.gov.in/
- Uttarakhand Bhulekh UK: https://bhulekh.uk.gov.in/
- Himachal LRC: https://lrc.hp.nic.in/
- Goa Revenue: https://www.goa.gov.in/department/revenue/
- Jharkhand Jharbhoomi: https://jharbhoomi.jharkhand.gov.in/
