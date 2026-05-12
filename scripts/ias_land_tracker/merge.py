"""Merge IAS + IPS officer rows into the unified master schema."""

from __future__ import annotations


MASTER_COLUMNS = [
    "Officer_Name",
    "Service",
    "Batch",
    "Cadre",
    "DOB",
    "Present_Posting",
    "State_Portal",
    "Portal_URL",
    "Portal_Captcha_Required",
    "Search_Instructions",
    "Expected_Land_Details",
    "Khasra_Plot_No",
    "Area_Acres",
    "Village_Tehsil_District",
    "Mutation_Date",
    "Remarks",
]


_EMPTY_ENRICHMENT = {
    "State_Portal": "",
    "Portal_URL": "",
    "Portal_Captcha_Required": "",
    "Search_Instructions": "",
    "Expected_Land_Details": "",
    "Khasra_Plot_No": "",
    "Area_Acres": "",
    "Village_Tehsil_District": "",
    "Mutation_Date": "",
    "Remarks": "",
}


def to_master_row(src: dict, service: str) -> dict:
    return {
        "Officer_Name": (src.get("full_name") or "").strip(),
        "Service": service,
        "Batch": (src.get("allotment_year_batch") or "").strip(),
        "Cadre": (src.get("cadre") or "").strip(),
        "DOB": (src.get("date_of_birth") or "").strip(),
        "Present_Posting": (src.get("present_posting_designation") or "").strip(),
        **_EMPTY_ENRICHMENT,
    }


def merge_ias_ips(ias_rows: list[dict], ips_rows: list[dict]) -> list[dict]:
    return [to_master_row(r, "IAS") for r in ias_rows] + [
        to_master_row(r, "IPS") for r in ips_rows
    ]
