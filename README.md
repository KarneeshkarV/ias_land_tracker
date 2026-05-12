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

## Layout

```
scripts/
  extract_ips_civil_list.py            all-India IPS extractor (existing)
  extract_ias_up_civil_list.py         UP-cadre IAS extractor (niyuktionline)
  build_master.py                      orchestrator CLI
  ias_land_tracker/                    pipeline package — one file per stage
    db.py                              sqlite → list[dict]
    csv_export.py                      DictWriter wrapper
    merge.py                           IAS+IPS → master schema
    enrich.py                          apply StateConfig to master rows
    markdown_report.py                 per-state Markdown table
    states/                            one file per state — registry pattern
      base.py                          StateConfig dataclass
      uttar_pradesh.py                 UP config (active)
      rajasthan.py                     RJ config (wired, dormant)
      karnataka.py                     KA config (wired, dormant)
      __init__.py                      STATE_REGISTRY + get_state()
```

## Run

```bash
uv run scripts/extract_ips_civil_list.py        # one-time: 4,539 IPS officers
uv run scripts/extract_ias_up_civil_list.py     # one-time: 542 UP IAS officers
uv run scripts/build_master.py --state UP       # produces all Phase 1 UP artifacts
```

## Add a new state

1. Create `scripts/ias_land_tracker/states/<state>.py` exporting a `StateConfig`.
2. Register it in `scripts/ias_land_tracker/states/__init__.py`.
3. Add a sibling `scripts/extract_ias_<code>_civil_list.py` if the state publishes a separate IAS list (or extend the existing IAS sqlite with another state's rows).
4. Run `uv run scripts/build_master.py --state <CODE>`.

No other code changes needed — the orchestrator is state-agnostic.

## Caveats

- All three portals scope name search to **District → Tehsil/Taluk → Village**. Civil List rows don't include home village, so instructions are templates the operator parameterizes per district.
- ~1,000 manual searches for UP cadre alone.
- Common-name false positives — disambiguate by father's name + DOB.
- Land in spouse / HUF / dependent name won't surface here; cross-check DoPT IPR filings.
- Portals use captchas — no automated scraping in this project.

## Sources

- IPS Civil List 2026: https://ips.gov.in/Empanelment/draftCivilList2026.pdf
- UP IAS Civil List: http://niyuktionline.upsdc.gov.in/civil-list-ias.htm
- UP Bhulekh: https://upbhulekh.gov.in/
- Rajasthan Apnakhata: https://apnakhata.raj.nic.in/
- Karnataka Bhoomi: https://landrecords.karnataka.gov.in/
