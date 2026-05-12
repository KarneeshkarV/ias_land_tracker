#!/usr/bin/env python3
"""Orchestrator: read IAS + IPS sqlite, merge, enrich for a state, write CSVs + Markdown.

Pipeline (intentionally thin — state-specific logic lives in state config modules):

  1. Read both sqlite DBs into list[dict].
  2. Merge into the master schema (adds Service column, normalises column names).
  3. Write per-service CSVs and the unenriched master CSV.
  4. Apply state enrichment (StateConfig from the registry) to master rows.
  5. Write the per-state enriched CSV and the per-state Markdown summary.

Use ``--all-states`` to merge IAS+IPS once, enrich **every** registered cadre in
one pass, and write a combined CSV of all officers whose cadre matched any
state (plus the full enriched master).

State configs are grouped under ``ias_land_tracker/states/with_captcha`` and
``.../without_captcha``; register new ones in ``states/__init__.py``.

CLI: ``--list-states``, ``--list-no-captcha``, ``--all-states``, or ``--state``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


# Make the sibling package importable when invoked as `python scripts/build_master.py`.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from ias_land_tracker.csv_export import write_dicts_to_csv  # noqa: E402
from ias_land_tracker.db import read_officers  # noqa: E402
from ias_land_tracker.enrich import (  # noqa: E402
    apply_all_registered_states,
    apply_state_enrichment,
    filter_enriched_rows,
    filter_to_state,
)
from ias_land_tracker.markdown_report import build_state_markdown_table  # noqa: E402
from ias_land_tracker.merge import (  # noqa: E402
    MASTER_COLUMNS,
    merge_ias_ips,
    to_master_row,
)
from ias_land_tracker.states import (  # noqa: E402
    STATE_REGISTRY,
    get_state,
    list_states_by_captcha,
)


_ROOT = _HERE.parent


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--list-states",
        action="store_true",
        help="Print all registered state codes and exit.",
    )
    parser.add_argument(
        "--list-no-captcha",
        action="store_true",
        help="Print state codes configured without a captcha step; then exit.",
    )
    parser.add_argument(
        "--all-states",
        action="store_true",
        help=(
            "Enrich for every state in the registry and write "
            "master_officers_all_states.csv plus master_officers_all_states_matched.csv."
        ),
    )
    parser.add_argument(
        "--state",
        required=False,
        choices=sorted(STATE_REGISTRY),
        help="State code from the registry.",
    )
    parser.add_argument("--limit", type=int, default=20, help="Rows in the Markdown summary.")
    parser.add_argument(
        "--ias-db",
        type=Path,
        default=_ROOT / "data" / "ias_civil_list_2026.sqlite",
    )
    parser.add_argument(
        "--ips-db",
        type=Path,
        default=_ROOT / "data" / "ips_civil_list_2026.sqlite",
    )
    parser.add_argument("--ias-table", default="ias_officers")
    parser.add_argument("--ips-table", default="ips_officers")
    parser.add_argument("--out-dir", type=Path, default=_ROOT / "data")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    if args.list_states:
        for code in sorted(STATE_REGISTRY):
            cfg = STATE_REGISTRY[code]
            cap = "captcha" if cfg.requires_captcha else "no-captcha"
            print(f"{code}\t{cfg.name}\t{cap}")
        return 0
    if args.list_no_captcha:
        for cfg in sorted(
            list_states_by_captcha(False), key=lambda c: c.code
        ):
            print(f"{cfg.code}\t{cfg.name}\t{cfg.portal_url}")
        return 0
    if args.all_states and args.state:
        print(
            "error: use either --all-states or --state, not both",
            file=sys.stderr,
        )
        return 2
    if not args.state and not args.all_states:
        print(
            "error: --state or --all-states is required unless --list-states or "
            "--list-no-captcha is given",
            file=sys.stderr,
        )
        return 2
    args.out_dir.mkdir(parents=True, exist_ok=True)

    ias_rows = read_officers(args.ias_db, args.ias_table)
    ips_rows = read_officers(args.ips_db, args.ips_table)
    print(f"[load] IAS rows: {len(ias_rows)} (from {args.ias_db})")
    print(f"[load] IPS rows: {len(ips_rows)} (from {args.ips_db})")

    ias_master = [to_master_row(r, "IAS") for r in ias_rows]
    ips_master = [to_master_row(r, "IPS") for r in ips_rows]
    write_dicts_to_csv(ias_master, args.out_dir / "ias_officers.csv", MASTER_COLUMNS)
    write_dicts_to_csv(ips_master, args.out_dir / "ips_officers.csv", MASTER_COLUMNS)

    master = merge_ias_ips(ias_rows, ips_rows)
    write_dicts_to_csv(master, args.out_dir / "master_officers.csv", MASTER_COLUMNS)
    print(f"[merge] master rows: {len(master)}")

    if args.all_states:
        counts = apply_all_registered_states(master, STATE_REGISTRY)
        for code in sorted(counts):
            cfg = STATE_REGISTRY[code]
            print(f"[enrich] {code} ({cfg.name}): {counts[code]} officers matched")
        matched = filter_enriched_rows(master)
        all_path = args.out_dir / "master_officers_all_states.csv"
        matched_path = args.out_dir / "master_officers_all_states_matched.csv"
        write_dicts_to_csv(master, all_path, MASTER_COLUMNS)
        write_dicts_to_csv(matched, matched_path, MASTER_COLUMNS)
        print(f"[write] {all_path} ({len(master)} rows, portal fields where cadre matched)")
        print(f"[write] {matched_path} ({len(matched)} rows, all configured cadres)")
        ias_n = sum(1 for r in matched if r.get("Service") == "IAS")
        ips_n = sum(1 for r in matched if r.get("Service") == "IPS")
        print(f"[summary] matched IAS: {ias_n}, matched IPS: {ips_n}")
        return 0

    state_cfg = get_state(args.state)
    enriched_count = apply_state_enrichment(master, state_cfg)
    print(f"[enrich] {state_cfg.name}: {enriched_count} officers matched")

    state_rows = filter_to_state(master, state_cfg)
    code = state_cfg.code.lower()
    state_csv = args.out_dir / f"master_officers_phase1_{code}.csv"
    write_dicts_to_csv(state_rows, state_csv, MASTER_COLUMNS)
    print(f"[write] {state_csv} ({len(state_rows)} rows)")

    md_path = args.out_dir / f"phase1_{code}_summary.md"
    md_path.write_text(
        build_state_markdown_table(state_rows, state_cfg, limit=args.limit),
        encoding="utf-8",
    )
    print(f"[write] {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
