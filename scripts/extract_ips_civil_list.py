#!/usr/bin/env python3
"""Extract the official IPS Draft Civil List 2026 into SQLite.

The source PDF is hosted on ips.gov.in and has a usable text layer, but the
Hindi text is OCR-noisy. This parser relies on the English table labels,
dates, identity numbers, and fixed-width layout emitted by pdftotext.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import subprocess
import sys
import urllib.request
from collections import Counter
from dataclasses import dataclass
from datetime import date
from pathlib import Path


SOURCE_URL = "https://ips.gov.in/Empanelment/draftCivilList2026.pdf"
SOURCE_PAGE = "https://ips.gov.in/ips_civillist.aspx"
AS_ON_DATE = "01/01/2026"
SOURCE_VERSION = "Draft IPS Civil List 2026"

DB_COLUMNS = [
    "Full Name",
    "Allotment Year / Batch",
    "Cadre",
    "Date of Birth",
    "Date of Retirement / Superannuation",
    "Present Posting / Designation",
    "Pay Level / Scale",
    "Educational Qualifications",
    "Source of Recruitment",
    "Identity No. / GOI ID",
    "Home State",
    "Date of Appointment to IPS",
    "Date of Appointment to Present Post",
    "Police Medals",
    "Remarks",
    "Source PDF",
    "Source Page",
    "Extraction Notes",
]

CADRES = [
    ("Arunachal Pradesh-Goa-Mizoram-UTs", "AGMUT"),
    ("Arunachal Pradesh-Goa-M izoram-UTs", "AGMUT"),
    ("Arunachal Pradesh-Goa-Mizoram-Union Territories", "AGMUT"),
    ("Assam-Meghalaya", "Assam-Meghalaya"),
    ("Assam -M eghalaya", "Assam-Meghalaya"),
    ("Andhra Pradesh", "Andhra Pradesh"),
    ("Bihar", "Bihar"),
    ("Chhattisgarh", "Chhattisgarh"),
    ("Gujarat", "Gujarat"),
    ("Haryana", "Haryana"),
    ("Himachal Pradesh", "Himachal Pradesh"),
    ("Him achal Pradesh", "Himachal Pradesh"),
    ("Jharkhand", "Jharkhand"),
    ("Karnataka", "Karnataka"),
    ("Kerala", "Kerala"),
    ("Madhya Pradesh", "Madhya Pradesh"),
    ("M adhya Pradesh", "Madhya Pradesh"),
    ("Maharashtra", "Maharashtra"),
    ("M aharashtra", "Maharashtra"),
    ("Manipur", "Manipur"),
    ("M anipur", "Manipur"),
    ("Nagaland", "Nagaland"),
    ("Odisha", "Odisha"),
    ("Punjab", "Punjab"),
    ("Rajasthan", "Rajasthan"),
    ("Sikkim", "Sikkim"),
    ("Tamil Nadu", "Tamil Nadu"),
    ("Telangana", "Telangana"),
    ("Tripura", "Tripura"),
    ("Uttar Pradesh", "Uttar Pradesh"),
    ("Uttarakhand", "Uttarakhand"),
    ("West Bengal", "West Bengal"),
    ("W est Bengal", "West Bengal"),
]

HOME_STATES = [
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chattisgarh",
    "Chhattisgarh",
    "Delhi",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jammu & Kashmir",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
]

QUALIFICATION_RE = re.compile(
    r"\b("
    r"BA|B\.A|B\.E|BE|BTECH|B\.TECH|B\.Tech|B Tech|BSc|B\.Sc|"
    r"MSc|M\.Sc|M Tech|M\.Tech|M\.A|MA|MBA|MBBS|MDPM|LLB|L\.L\.B|LL\.B|"
    r"LLM|M\.Phil|Ph\.?D|PG|PGD|Degree|Graduate|Graduation|Bachelor|"
    r"Master|Integrated|ACS|ICWA|AMIE|BDS|B\.D\.S|B\.Com|B Com|"
    r"B\.V\.Sc|HONS|Hons|Nautical|Agriculture|Engineering|Engg"
    r")\b",
    re.IGNORECASE,
)
DATE_RE = re.compile(r"\b\d{2}/\s?\d{2}/\d{4}\b")
ID_RE = re.compile(r"\b\d{8}\b")
LEVEL_RE = re.compile(r"\bLevel\s+\d+\s*A?\b", re.IGNORECASE)
ALLOTMENT_RE = re.compile(r"Allotment Year\s*:\s*(\d{4})")
ROW_RE = re.compile(
    r"^\s*(\d{1,3})\s+.*(?:\bRR\b|\bSPS\b|\bSCS\b|\bsp\s*s\b|\bsps\b).*\d{2}/\s?\d{2}/\d{4}",
    re.IGNORECASE,
)


@dataclass
class RawBlock:
    serial: int
    allotment_year: str
    cadre: str
    page: int
    lines: list[str]


def clean_space(value: str) -> str:
    value = value.replace("\x0c", " ")
    value = re.sub(r"\s+", " ", value)
    return value.strip(" ,;")


def normalize_date(value: str) -> str:
    return re.sub(r"/\s+", "/", value)


def run(cmd: list[str]) -> str:
    result = subprocess.run(cmd, check=True, text=True, capture_output=True)
    return result.stdout


def download(url: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.stat().st_size > 0:
        return
    with urllib.request.urlopen(url, timeout=60) as response:
        path.write_bytes(response.read())


def convert_pdf_to_text(pdf_path: Path, text_path: Path) -> None:
    text_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["pdftotext", "-layout", str(pdf_path), str(text_path)],
        check=True,
    )


def pdf_page_count(pdf_path: Path) -> int | None:
    try:
        info = run(["pdfinfo", str(pdf_path)])
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    match = re.search(r"^Pages:\s+(\d+)", info, re.MULTILINE)
    return int(match.group(1)) if match else None


def find_cadre(lines: list[str], current: str) -> str:
    header = "\n".join(lines[:8])
    for needle, normalized in CADRES:
        if needle in header:
            return normalized
    return current


def split_columns(line: str) -> tuple[str, str, str, str, str]:
    padded = line.rstrip("\n")
    return (
        padded[5:34],
        padded[34:55],
        padded[55:73],
        padded[73:113],
        padded[113:],
    )


def split_visible_fields(value: str) -> list[str]:
    return [clean_space(part) for part in re.split(r"\s{2,}", value.strip()) if clean_space(part)]


def looks_like_medal(value: str) -> bool:
    return bool(
        re.search(
            r"\b(PMMS|PPMDS|AUSP|ASSP|USP|PSM|PSPM|PMG|UNPM|MSM|KSM|MMSP|"
            r"Medal|Comm?\.?|Me-\d{4}|Police\s*\(Spl)",
            value,
            re.IGNORECASE,
        )
    )


def parse_blocks(text: str) -> list[RawBlock]:
    blocks: list[RawBlock] = []
    current_cadre = ""
    current_year = ""
    current_block: RawBlock | None = None

    for page_no, page in enumerate(text.split("\f"), start=1):
        page_lines = page.splitlines()
        current_cadre = find_cadre(page_lines, current_cadre)

        for line in page_lines:
            year_match = ALLOTMENT_RE.search(line)
            if year_match:
                current_year = year_match.group(1)
                continue

            row_match = ROW_RE.match(line)
            if row_match and current_cadre and current_year:
                if current_block:
                    blocks.append(current_block)
                current_block = RawBlock(
                    serial=int(row_match.group(1)),
                    allotment_year=current_year,
                    cadre=current_cadre,
                    page=page_no,
                    lines=[line],
                )
                continue

            if current_block:
                if is_non_data_line(line):
                    continue
                current_block.lines.append(line)

    if current_block:
        blocks.append(current_block)
    return blocks


def is_non_data_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if stripped in {normalized for _, normalized in CADRES}:
        return True
    if any(stripped == needle for needle, _ in CADRES):
        return True
    if stripped in {"(1)", "(2)", "(3)", "(4)", "(5)", "(6)"}:
        return True
    if stripped.startswith("(1)") and "(6)" in stripped:
        return True
    if re.fullmatch(r"\d+", stripped):
        return True
    if "Name of the IPS officer" in line or "S/Shri" in line:
        return True
    if "Source of" in line or "Police Medals" in line:
        return True
    if "Authorised Cadre Strength" in line:
        return True
    return False


def all_dates(lines: list[str]) -> list[str]:
    dates: list[str] = []
    for line in lines:
        dates.extend(normalize_date(match.group(0)) for match in DATE_RE.finditer(line))
    return dates


def source_of_recruitment(lines: list[str]) -> str:
    first = " ".join(lines[:2])
    match = re.search(r"\b(RR|SPS|SCS)\b", first, re.IGNORECASE)
    if match:
        return match.group(1).upper()
    match = re.search(r"\bsp\s*s\b", first, re.IGNORECASE)
    return "SPS" if match else ""


def identity_number(lines: list[str]) -> str:
    for line in lines:
        match = ID_RE.search(line)
        if match:
            return match.group(0)
    return ""


def looks_like_name(value: str) -> bool:
    value = clean_space(value)
    if not value or len(value) < 3:
        return False
    if QUALIFICATION_RE.search(value):
        return False
    if re.search(r"\d{2}/\d{2}/\d{4}|\d{8}|Level\s+\d+", value, re.IGNORECASE):
        return False
    if any(state == value for state in HOME_STATES):
        return False
    tokens = re.findall(r"[A-Za-z][A-Za-z.'-]*", value)
    if not tokens:
        return False
    useful = [token for token in tokens if len(token) > 1 and re.search(r"[aeiouAEIOU]", token)]
    return len(useful) >= 1 and len(" ".join(tokens)) >= 3


def name_score(value: str) -> tuple[int, int, int]:
    tokens = re.findall(r"[A-Za-z][A-Za-z.'-]*", value)
    useful = [token for token in tokens if len(token) > 1 and re.search(r"[aeiouAEIOU]", token)]
    caps = [token for token in tokens if token[:1].isupper() or token.isupper()]
    return (len(useful), len(caps), len(value))


def remove_home_state(value: str) -> str:
    cleaned = clean_space(value)
    for state in sorted(HOME_STATES, key=len, reverse=True):
        cleaned = re.sub(rf"\b{re.escape(state)}\b.*$", "", cleaned).strip()
    return clean_space(cleaned)


def extract_name(lines: list[str], officer_id: str) -> tuple[str, list[str]]:
    candidates: list[str] = []
    notes: list[str] = []

    if officer_id:
        for line in lines:
            if officer_id in line:
                left = line[: line.index(officer_id)]
                left = re.sub(r"^\s*\d{1,3}\s+", "", left)
                left = re.sub(r"\b(RR|SPS|SCS|sp\s*s)\b", "", left, flags=re.IGNORECASE)
                left = re.sub(r"\s+\d+$", "", left)
                left = clean_space(left)
                if looks_like_name(left):
                    candidates.append(left)

    for line in lines:
        col2, _, _, _, _ = split_columns(line)
        for raw in (col2, remove_home_state(line)):
            raw = re.sub(r"^\s*\d{1,3}\s+", "", raw)
            raw = re.sub(r"\b(RR|SPS|SCS|sp\s*s)\b", "", raw, flags=re.IGNORECASE)
            raw = re.sub(r"\s+\d+$", "", raw)
            raw = clean_space(raw)
            if looks_like_name(raw):
                candidates.append(raw)

    if not candidates:
        notes.append("missing_full_name")
        return "", notes

    # Prefer the name next to the identity number; otherwise the strongest
    # Latin-script candidate from the officer block.
    unique = list(dict.fromkeys(candidates))
    return max(unique, key=name_score), notes


def extract_home_state(lines: list[str]) -> str:
    col3_text = " ".join(split_columns(line)[1] for line in lines)
    normalized = clean_space(col3_text)
    for state in sorted(HOME_STATES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(state)}\b", normalized):
            return "Chhattisgarh" if state == "Chattisgarh" else state

    full = clean_space(" ".join(lines))
    for state in sorted(HOME_STATES, key=len, reverse=True):
        if re.search(rf"\b{re.escape(state)}\b", full):
            return "Chhattisgarh" if state == "Chattisgarh" else state
    return ""


def extract_education(lines: list[str], name: str, home_state: str) -> str:
    pieces: list[str] = []
    for line in lines:
        value = clean_space(line)
        if name and name in value:
            continue
        value = ID_RE.sub("", value)
        value = DATE_RE.sub("", value)
        value = LEVEL_RE.sub("", value)
        value = re.sub(r"^\d{1,3}\s+", "", value)
        value = re.sub(r"\b(RR|SPS|SCS|sp\s*s)\b", "", value, flags=re.IGNORECASE)
        for state in sorted(HOME_STATES, key=len, reverse=True):
            value = re.sub(rf"\b{re.escape(state)}\b.*$", "", value).strip()
        value = re.sub(r"^\d{1,3}\s+", "", value).strip()
        if not value or value == name or value == home_state:
            continue
        if name and value in name:
            continue
        if QUALIFICATION_RE.search(value):
            pieces.append(value)
    return clean_space(" ".join(dict.fromkeys(pieces)))


def looks_like_qualification_continuation(value: str) -> bool:
    if not value or looks_like_name(value):
        return False
    if re.search(r"\d{8}|\d{2}/\d{2}/\d{4}|Level\s+\d+", value, re.IGNORECASE):
        return False
    return bool(re.search(r"[A-Za-z]", value))


def extract_posting(lines: list[str]) -> str:
    pieces: list[str] = []
    for line in lines:
        if LEVEL_RE.search(line):
            continue

        source_match = re.search(r"\b(RR|SPS|SCS|sp\s*s)\b", line, re.IGNORECASE)
        dates = list(DATE_RE.finditer(line))
        if source_match and dates:
            value = line[dates[0].end() :]
            fields = split_visible_fields(value)
            if fields and not DATE_RE.fullmatch(fields[0]):
                pieces.append(fields[0])
            continue

        if ID_RE.search(line) and dates:
            # Identity lines normally carry appointment dates, not posting text.
            fields = split_visible_fields(line[dates[-1].end() :])
            if fields and not DATE_RE.fullmatch(fields[0]) and not looks_like_medal(fields[0]):
                pieces.append(fields[0])
            continue

        if QUALIFICATION_RE.search(line) or extract_home_state([line]):
            continue

        if not ID_RE.search(line) and not dates:
            fields = split_visible_fields(line)
            if fields and not DATE_RE.fullmatch(fields[0]) and not looks_like_medal(fields[0]):
                pieces.append(fields[0])
    return clean_space(" ".join(pieces))


def extract_medals(lines: list[str]) -> str:
    pieces: list[str] = []
    for line in lines:
        source_match = re.search(r"\b(RR|SPS|SCS|sp\s*s)\b", line, re.IGNORECASE)
        dates = list(DATE_RE.finditer(line))
        if source_match and dates:
            fields = split_visible_fields(line[dates[0].end() :])
            if len(fields) > 1:
                pieces.extend(fields[1:])
            continue
        if ID_RE.search(line) and dates:
            fields = split_visible_fields(line[dates[-1].end() :])
            if len(fields) > 1:
                pieces.extend(fields[1:])
            elif fields and looks_like_medal(fields[0]):
                pieces.append(fields[0])
            continue
        fields = split_visible_fields(line)
        if fields and looks_like_medal(fields[-1]) and not LEVEL_RE.fullmatch(fields[-1]):
            pieces.append(fields[-1])
    return clean_space(" ".join(pieces))


def extract_pay_level(lines: list[str]) -> str:
    text = " ".join(lines)
    matches = [clean_space(match.group(0).title()) for match in LEVEL_RE.finditer(text)]
    return matches[-1] if matches else ""


def retirement_date(dob: str) -> str:
    try:
        day, month, year = map(int, dob.split("/"))
        retirement_year = year + 60
        if month == 12:
            return f"31/12/{retirement_year:04d}"
        next_month = date(retirement_year, month + 1, 1)
        last_day = (next_month.toordinal() - 1)
        retire = date.fromordinal(last_day)
        return retire.strftime("%d/%m/%Y")
    except ValueError:
        return ""


def parse_officer(block: RawBlock) -> dict[str, str]:
    notes: list[str] = []
    dates = all_dates(block.lines)
    dob = dates[0] if len(dates) >= 1 else ""
    ips_appointment = dates[1] if len(dates) >= 2 else ""
    present_post_date = dates[2] if len(dates) >= 3 else ""
    officer_id = identity_number(block.lines)
    name, name_notes = extract_name(block.lines, officer_id)
    notes.extend(name_notes)
    source = source_of_recruitment(block.lines)
    home_state = extract_home_state(block.lines)
    education = extract_education(block.lines, name, home_state)
    posting = extract_posting(block.lines)
    pay = extract_pay_level(block.lines)
    medals = extract_medals(block.lines)
    retirement = retirement_date(dob) if dob else ""

    if retirement:
        notes.append("date_of_retirement_derived_from_dob_age_60_end_of_month")
    if not dob:
        notes.append("missing_dob")
    if not officer_id:
        notes.append("missing_identity_no")
    if not source:
        notes.append("missing_source_of_recruitment")
    if not posting:
        notes.append("missing_present_posting")
    if not pay:
        notes.append("missing_pay_level")

    return {
        "Full Name": name,
        "Allotment Year / Batch": block.allotment_year,
        "Cadre": block.cadre,
        "Date of Birth": dob,
        "Date of Retirement / Superannuation": retirement,
        "Present Posting / Designation": posting,
        "Pay Level / Scale": pay,
        "Educational Qualifications": education,
        "Source of Recruitment": source,
        "Identity No. / GOI ID": officer_id,
        "Home State": home_state,
        "Date of Appointment to IPS": ips_appointment,
        "Date of Appointment to Present Post": present_post_date,
        "Police Medals": medals,
        "Remarks": "",
        "Source PDF": SOURCE_URL,
        "Source Page": str(block.page),
        "Extraction Notes": "; ".join(dict.fromkeys(notes)),
    }


def sqlite_column_name(column: str) -> str:
    return (
        column.lower()
        .replace(" / ", "_")
        .replace(" ", "_")
        .replace(".", "")
        .replace("/", "_")
    )


def write_sqlite(rows: list[dict[str, str]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    db_columns = [sqlite_column_name(column) for column in DB_COLUMNS]
    with sqlite3.connect(path) as connection:
        connection.execute("DROP TABLE IF EXISTS ips_officers")
        connection.execute("DROP TABLE IF EXISTS extraction_metadata")
        columns_sql = ",\n".join(f"  {column} TEXT" for column in db_columns)
        connection.execute(
            f"""
            CREATE TABLE ips_officers (
              id INTEGER PRIMARY KEY AUTOINCREMENT,
{columns_sql}
            )
            """
        )
        placeholders = ", ".join("?" for _ in db_columns)
        connection.executemany(
            f"""
            INSERT INTO ips_officers ({", ".join(db_columns)})
            VALUES ({placeholders})
            """,
            [[row[column] for column in DB_COLUMNS] for row in rows],
        )
        connection.execute(
            """
            CREATE TABLE extraction_metadata (
              key TEXT PRIMARY KEY,
              value TEXT NOT NULL
            )
            """
        )
        connection.executemany(
            "INSERT INTO extraction_metadata (key, value) VALUES (?, ?)",
            [
                ("source_page", SOURCE_PAGE),
                ("source_pdf", SOURCE_URL),
                ("source_version", SOURCE_VERSION),
                ("as_on_date", AS_ON_DATE),
                ("total_officers_extracted", str(len(rows))),
            ],
        )
        connection.execute(
            "CREATE INDEX idx_ips_officers_identity_no ON ips_officers(identity_no_goi_id)"
        )
        connection.execute("CREATE INDEX idx_ips_officers_cadre ON ips_officers(cadre)")
        connection.execute(
            "CREATE INDEX idx_ips_officers_batch ON ips_officers(allotment_year_batch)"
        )


def write_summary(
    rows: list[dict[str, str]],
    blocks: list[RawBlock],
    pdf_path: Path,
    output_db: Path,
    output_json: Path,
) -> None:
    ids = [row["Identity No. / GOI ID"] for row in rows if row["Identity No. / GOI ID"]]
    duplicate_ids = sorted([officer_id for officer_id, count in Counter(ids).items() if count > 1])
    missing_by_column = {
        column: sum(1 for row in rows if not row[column])
        for column in DB_COLUMNS
        if column not in {"Remarks", "Extraction Notes"}
    }
    warning_rows = [
        {
            "row_number": index,
            "name": row["Full Name"],
            "identity_no": row["Identity No. / GOI ID"],
            "cadre": row["Cadre"],
            "page": row["Source Page"],
            "notes": row["Extraction Notes"],
        }
        for index, row in enumerate(rows, start=1)
        if row["Extraction Notes"].replace(
            "date_of_retirement_derived_from_dob_age_60_end_of_month", ""
        ).strip("; ")
    ]
    summary = {
        "source_page": SOURCE_PAGE,
        "source_pdf": SOURCE_URL,
        "source_version": SOURCE_VERSION,
        "as_on_date": AS_ON_DATE,
        "pdf_path": str(pdf_path),
        "pdf_pages": pdf_page_count(pdf_path),
        "output_sqlite": str(output_db),
        "sqlite_table": "ips_officers",
        "total_officers_extracted": len(rows),
        "cadre_counts": dict(sorted(Counter(row["Cadre"] for row in rows).items())),
        "batch_counts": dict(sorted(Counter(row["Allotment Year / Batch"] for row in rows).items())),
        "duplicate_identity_numbers": duplicate_ids,
        "missing_by_column": missing_by_column,
        "warning_row_count": len(warning_rows),
        "warning_rows": warning_rows,
        "raw_blocks_detected": len(blocks),
    }
    output_json.parent.mkdir(parents=True, exist_ok=True)
    output_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, default=Path("data/source/draftCivilList2026.pdf"))
    parser.add_argument("--text", type=Path, default=Path("data/source/draftCivilList2026.txt"))
    parser.add_argument("--db", type=Path, default=Path("data/ips_civil_list_2026.sqlite"))
    parser.add_argument("--summary", type=Path, default=Path("data/ips_civil_list_2026_summary.json"))
    parser.add_argument("--skip-download", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_arg_parser().parse_args(argv)

    try:
        if not args.skip_download:
            download(SOURCE_URL, args.pdf)
        if not args.pdf.exists():
            raise FileNotFoundError(f"PDF not found: {args.pdf}")
        convert_pdf_to_text(args.pdf, args.text)
        text = args.text.read_text(encoding="utf-8", errors="replace")
        blocks = parse_blocks(text)
        rows = [parse_officer(block) for block in blocks]
        write_sqlite(rows, args.db)
        write_summary(rows, blocks, args.pdf, args.db, args.summary)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"extract_ips_civil_list.py: {exc}", file=sys.stderr)
        return 1

    print(f"Wrote {len(rows)} officers to {args.db}")
    print(f"Wrote summary to {args.summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
