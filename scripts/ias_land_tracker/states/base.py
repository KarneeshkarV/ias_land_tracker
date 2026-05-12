"""The StateConfig contract every state file must satisfy."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StateConfig:
    """One state's portal + cadre-matching + instruction-template config.

    Adding a new state = create states/<name>.py exporting a StateConfig
    instance, then register it in states/__init__.py. No other code changes.
    """

    code: str
    name: str
    cadre_labels: tuple[str, ...]
    portal_name: str
    portal_url: str
    search_instructions_template: str
    default_remarks: str
