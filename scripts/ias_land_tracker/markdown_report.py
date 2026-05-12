"""Markdown table builder for per-state phase summaries."""

from __future__ import annotations

from .states.base import StateConfig


_COLUMNS = [
    "#",
    "Officer_Name",
    "Service",
    "Batch",
    "DOB",
    "Present_Posting",
    "Search_Instructions",
]


def _cell(value) -> str:
    if value is None:
        return ""
    text = str(value)
    return text.replace("|", "\\|").replace("\n", "<br>")


def build_state_markdown_table(
    rows: list[dict], state_cfg: StateConfig, limit: int = 20
) -> str:
    captcha_line = (
        "yes (public search path)"
        if state_cfg.requires_captcha
        else "no (configured public path — re-verify)"
    )
    head = (
        f"# Phase 1 — {state_cfg.name} Cadre Officers (first {limit} of {len(rows)})\n\n"
        f"**Portal:** [{state_cfg.portal_name}]({state_cfg.portal_url})\n\n"
        f"**Captcha on configured public path:** {captcha_line}\n\n"
        f"**Cadre labels matched:** {', '.join(state_cfg.cadre_labels)}\n\n"
    )
    header_row = "| " + " | ".join(_COLUMNS) + " |\n"
    sep_row = "|" + "|".join(["---"] * len(_COLUMNS)) + "|\n"
    body_rows = []
    for idx, row in enumerate(rows[:limit], start=1):
        cells = [
            str(idx),
            _cell(row.get("Officer_Name", "")),
            _cell(row.get("Service", "")),
            _cell(row.get("Batch", "")),
            _cell(row.get("DOB", "")),
            _cell(row.get("Present_Posting", "")),
            _cell(row.get("Search_Instructions", "")),
        ]
        body_rows.append("| " + " | ".join(cells) + " |")
    table = header_row + sep_row + "\n".join(body_rows) + "\n"
    footer = (
        f"\n**Total {state_cfg.name}-cadre officers enriched:** {len(rows)}\n\n"
        f"**Next state:** run `python scripts/build_master.py --state <CODE>` "
        f"(no code changes required to add more states — see "
        f"`scripts/ias_land_tracker/states/`).\n"
    )
    return head + table + footer
