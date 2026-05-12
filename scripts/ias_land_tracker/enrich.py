"""Apply state-specific enrichment to master rows.

Looks up each row's Cadre against the active StateConfig's cadre_labels;
when matched, fills State_Portal, Portal_URL, Search_Instructions, Remarks.
"""

from __future__ import annotations

from .states.base import StateConfig


def _matches(cadre_value: str, labels: tuple[str, ...]) -> bool:
    if not cadre_value:
        return False
    normalized = cadre_value.strip().lower()
    return any(normalized == label.strip().lower() for label in labels)


def apply_state_enrichment(rows: list[dict], state_cfg: StateConfig) -> int:
    enriched = 0
    for row in rows:
        if not _matches(row.get("Cadre", ""), state_cfg.cadre_labels):
            continue
        row["State_Portal"] = state_cfg.portal_name
        row["Portal_URL"] = state_cfg.portal_url
        row["Portal_Captcha_Required"] = (
            "yes" if state_cfg.requires_captcha else "no"
        )
        row["Search_Instructions"] = state_cfg.search_instructions_template.format(
            full_name=row.get("Officer_Name", "")
        )
        existing = (row.get("Remarks") or "").strip()
        row["Remarks"] = (
            state_cfg.default_remarks
            if not existing
            else f"{existing}; {state_cfg.default_remarks}"
        )
        enriched += 1
    return enriched


def filter_to_state(rows: list[dict], state_cfg: StateConfig) -> list[dict]:
    return [r for r in rows if _matches(r.get("Cadre", ""), state_cfg.cadre_labels)]
