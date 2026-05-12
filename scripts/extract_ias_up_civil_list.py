#!/usr/bin/env python3
"""Extract the UP-cadre IAS Civil List into SQLite.

Source: UP Department of Appointment & Personnel
        http://niyuktionline.upsdc.gov.in/civil-list-ias.htm

The all-India IAS Civil List on DoPT (easy.nic.in/civilListIAS) is gated behind
an interactive search UI and is not bulk-downloadable as a PDF/CSV. The UP
state government publishes its own UP-cadre IAS list as a plain HTML table on
the niyuktionline portal (542 officers as of May 2026). For Phase 1 — which is
UP-only — this source is sufficient and authoritative.

Phase 2 (Rajasthan) and Phase 3 (Karnataka) will need their own per-state
extractors (sibling files extract_ias_rj_civil_list.py, extract_ias_ka_civil_list.py)
because each state's All-India-Services portal publishes their cadre's IAS
list at a different URL. The modular state-config pattern in
scripts/ias_land_tracker/states/ keeps the orchestrator agnostic to this.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import urllib.request
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


SOURCE_URL = "http://niyuktionline.upsdc.gov.in/civil-list-ias.htm"
SOURCE_VERSION = "UP IAS Civil List (niyuktionline.upsdc.gov.in)"
AS_ON_DATE = "01/01/2026"

# Schema mirrors the IPS schema where columns exist, with two UP-specific extras.
DB_COLUMNS = [
    "full_name",
    "allotment_year_batch",
    "cadre",
    "date_of_birth",
    "date_of_retirement_superannuation",
    "present_posting_designation",
    "pay_level_scale",
    "educational_qualifications",
    "source_of_recruitment",
    "identity_no_goi_id",
    "home_state",
    "date_of_appointment_to_ias",
    "date_of_appointment_to_present_post",
    "awards_decorations",
    "remarks",
    "source_pdf",
    "source_page",
    "extraction_notes",
    "up_id_number",
    "place_of_posting",
]


class OfficerTableParser(HTMLParser):
    """Streaming HTML parser that captures every <tr>'s text-only cell values."""

    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[str]] = []
        self._in_row = False
        self._in_cell = False
        self._current_row: list[str] = []
        self._current_cell: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "tr":
            self._in_row = True
            self._current_row = []
        elif tag in {"td", "th"} and self._in_row:
            self._in_cell = True
            self._current_cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in {"td", "th"} and self._in_cell:
            text = "".join(self._current_cell)
            self._current_row.append(_clean(text))
            self._in_cell = False
            self._current_cell = []
        elif tag == "tr" and self._in_row:
            if self._current_row:
                self.rows.append(self._current_row)
            self._in_row = False

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._current_cell.append(data)


_WS_RE = re.compile(r"\s+")


def _clean(text: str) -> str:
    text = text.replace("\xa0", " ").replace("​", "")
    return _WS_RE.sub(" ", text).strip()


def download(url: str, path: Path, force: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 0 and not force:
        return
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        path.write_bytes(response.read())


def parse_officer_rows(html: str) -> list[list[str]]:
    parser = OfficerTableParser()
    parser.feed(html)
    return parser.rows


def is_officer_row(cells: list[str]) -> bool:
    """A real officer row starts with a numeric Sl No and has >= 7 cells."""
    if len(cells) < 7:
        return False
    if not cells[0] or not cells[0].isdigit():
        return False
    return True


def to_record(cells: list[str], row_index: int) -> dict[str, str]:
    """Map a parsed <tr>'s cells to the DB column schema.

    Source columns (in order): SlNo, UP ID, GOI ID, Name, Batch, Cadre,
                               Present Posting, Place Of Posting, [View link?]
    """
    notes: list[str] = []
    # Defensive padding so missing trailing cells don't crash.
    padded = cells + [""] * (9 - len(cells)) if len(cells) < 9 else cells

    up_id = padded[1]
    goi_id = padded[2]
    name = padded[3]
    batch = padded[4]
    cadre = padded[5] or "UP"
    posting = padded[6]
    place = padded[7]

    if not name:
        notes.append("missing_full_name")
    if not goi_id:
        notes.append("missing_goi_id")
    if not batch:
        notes.append("missing_batch")
    if not posting:
        notes.append("missing_present_posting")

    record = {col: "" for col in DB_COLUMNS}
    record.update(
        {
            "full_name": name,
            "allotment_year_batch": batch,
            "cadre": _normalize_cadre(cadre),
            "present_posting_designation": posting,
            "identity_no_goi_id": goi_id,
            "remarks": "",
            "source_pdf": SOURCE_URL,
            "source_page": str(row_index),
            "extraction_notes": "; ".join(notes),
            "up_id_number": up_id,
            "place_of_posting": place,
        }
    )
    return record


def _normalize_cadre(value: str) -> str:
    """The UP page lists every officer's cadre as 'UP'. Normalise to the
    DoPT-style label that the IPS data uses ('Uttar Pradesh'), so the
    enrichment step matches both services with the same StateConfig."""
    if value.strip().upper() in {"UP", "U.P."}:
        return "Uttar Pradesh"
    return value.strip()


def write_sqlite(rows: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute("DROP TABLE IF EXISTS ias_officers")
        conn.execute("DROP TABLE IF EXISTS extraction_metadata")
        columns_sql = ",\n".join(f"  {col} TEXT" for col in DB_COLUMNS)
        conn.execute(
            f"""
            CREATE TABLE ias_officers (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
{columns_sql}
            )
            """
        )
        placeholders = ", ".join("?" for _ in DB_COLUMNS)
        conn.executemany(
            f"INSERT INTO ias_officers ({', '.join(DB_COLUMNS)}) "
            f"VALUES ({placeholders})",
            [[row[col] for col in DB_COLUMNS] for row in rows],
        )
        conn.execute(
            """
            CREATE TABLE extraction_metadata (
              key TEXT PRIMARY KEY,
              value TEXT NOT NULL
            )
            """
        )
        conn.executemany(
            "INSERT INTO extraction_metadata (key, value) VALUES (?, ?)",
            [
                ("source_url", SOURCE_URL),
                ("source_version", SOURCE_VERSION),
                ("as_on_date", AS_ON_DATE),
                ("total_officers_extracted", str(len(rows))),
                ("scope", "UP-cadre IAS officers only (state-specific source)"),
            ],
        )
        conn.execute(
            "CREATE INDEX idx_ias_officers_goi_id ON ias_officers(identity_no_goi_id)"
        )
        conn.execute("CREATE INDEX idx_ias_officers_cadre ON ias_officers(cadre)")
        conn.execute("CREATE INDEX idx_ias_officers_batch ON ias_officers(allotment_year_batch)")


def write_summary(rows: list[dict[str, str]], path: Path, html_path: Path) -> None:
    goi_ids = [row["identity_no_goi_id"] for row in rows if row["identity_no_goi_id"]]
    duplicates = sorted([oid for oid, count in Counter(goi_ids).items() if count > 1])
    missing_by_column = {
        col: sum(1 for row in rows if not row[col])
        for col in DB_COLUMNS
        if col not in {"remarks", "extraction_notes"}
    }
    warning_rows = [
        {
            "row_number": idx,
            "name": row["full_name"],
            "goi_id": row["identity_no_goi_id"],
            "notes": row["extraction_notes"],
        }
        for idx, row in enumerate(rows, start=1)
        if row["extraction_notes"]
    ]
    summary = {
        "source_url": SOURCE_URL,
        "source_version": SOURCE_VERSION,
        "as_on_date": AS_ON_DATE,
        "html_path": str(html_path),
        "scope": "UP-cadre IAS officers only",
        "total_officers_extracted": len(rows),
        "batch_counts": dict(sorted(Counter(r["allotment_year_batch"] for r in rows).items())),
        "cadre_counts": dict(sorted(Counter(r["cadre"] for r in rows).items())),
        "duplicate_goi_ids": duplicates,
        "missing_by_column": missing_by_column,
        "warning_row_count": len(warning_rows),
        "warning_rows": warning_rows[:50],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--html",
        type=Path,
        default=Path("data/source/up_civil_list_ias.html"),
        help="Local cache path for the niyuktionline HTML.",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=Path("data/ias_civil_list_2026.sqlite"),
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path("data/ias_civil_list_2026_summary.json"),
    )
    parser.add_argument(
        "--skip-download",
        action="store_true",
        help="Use the cached HTML file instead of fetching the URL.",
    )
    parser.add_argument(
        "--force-download",
        action="store_true",
        help="Re-fetch the URL even if a cached HTML file exists.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)
    try:
        if not args.skip_download:
            download(SOURCE_URL, args.html, force=args.force_download)
        if not args.html.exists():
            raise FileNotFoundError(f"HTML not found: {args.html}")
        html = args.html.read_text(encoding="utf-8", errors="replace")
        all_rows = parse_officer_rows(html)
        officer_rows = [row for row in all_rows if is_officer_row(row)]
        records = [to_record(row, idx + 1) for idx, row in enumerate(officer_rows)]
        write_sqlite(records, args.db)
        write_summary(records, args.summary, args.html)
    except (OSError, urllib.error.URLError) as exc:
        print(f"extract_ias_up_civil_list.py: {exc}", file=sys.stderr)
        return 1
    print(
        f"Wrote {len(records)} UP-cadre IAS officers to {args.db} "
        f"(raw <tr> rows seen: {len(all_rows)})"
    )
    print(f"Wrote summary to {args.summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
