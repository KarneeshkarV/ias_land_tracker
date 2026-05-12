"""The StateConfig contract every state file must satisfy."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StateConfig:
    """One state's portal + cadre-matching + instruction-template config.

    States are grouped in package subfolders (`with_captcha`, `without_captcha`)
    for clarity; the registry in ``states/__init__.py`` is the single import surface.

    ``requires_captcha`` describes the **public** name / RoR lookup path described
    in ``search_instructions_template``. Portals change often — operators should
    re-verify before any automation.
    """

    code: str
    name: str
    cadre_labels: tuple[str, ...]
    portal_name: str
    portal_url: str
    search_instructions_template: str
    default_remarks: str
    requires_captcha: bool = True
