"""Apply state-specific enrichment to master rows.

Looks up each row's Cadre against the active StateConfig's cadre_labels;
when matched, fills State_Portal, Portal_URL, Search_Instructions, Remarks.
"""

from __future__ import annotations

from collections.abc import Mapping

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


def apply_all_registered_states(
    rows: list[dict], registry: Mapping[str, StateConfig]
) -> dict[str, int]:
    """Run ``apply_state_enrichment`` once per registry entry (sorted by code).

    Cadre label sets are expected to be disjoint across states so each officer
    row is enriched at most once; if two configs share a label, the earlier
    code in sort order wins for matching rows (avoid overlapping labels).
    """
    counts: dict[str, int] = {}
    for code in sorted(registry):
        counts[code] = apply_state_enrichment(rows, registry[code])
    return counts


def filter_enriched_rows(rows: list[dict]) -> list[dict]:
    """Rows that received any portal enrichment (``State_Portal`` non-empty)."""
    return [r for r in rows if (r.get("State_Portal") or "").strip()]
