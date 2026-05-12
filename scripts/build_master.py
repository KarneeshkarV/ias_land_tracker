#!/usr/bin/env python3
"""Orchestrator: read IAS + IPS sqlite, merge, enrich for a state, write CSVs + Markdown.

Pipeline (intentionally thin — all state-specific logic lives in state config files):
  1. Read both sqlite DBs into list[dict].
  2. Merge into the master schema (adds Service column, normalises column names).
  3. Write per-service CSVs and the unenriched master CSV.
  4. Apply state enrichment (StateConfig from the registry) to master rows.
  5. Write the per-state enriched CSV and the per-state Markdown summary.

Adding a new state needs ZERO changes here — just register its StateConfig in
scripts/ias_land_tracker/states/__init__.py.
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
from ias_land_tracker.enrich import apply_state_enrichment, filter_to_state  # noqa: E402
from ias_land_tracker.markdown_report import build_state_markdown_table  # noqa: E402
from ias_land_tracker.merge import (  # noqa: E402
    MASTER_COLUMNS,
    merge_ias_ips,
    to_master_row,
)
from ias_land_tracker.states import STATE_REGISTRY, get_state  # noqa: E402


_ROOT = _HERE.parent


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--state",
        required=True,
        choices=sorted(STATE_REGISTRY),
        help="State code from the registry (UP/RJ/KA).",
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
