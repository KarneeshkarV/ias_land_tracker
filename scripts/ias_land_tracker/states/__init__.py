"""State registry and helpers.

States live in subpackages for maintainability:

* ``with_captcha`` — portals whose operator instructions include a captcha step.
* ``without_captcha`` — portals configured for a **public** lookup path with no
  captcha in the documented steps (re-verify before automation).

To add a state: add a module under the appropriate subpackage, export a
``StateConfig`` instance, import it below, and append to ``STATE_REGISTRY``.
"""

from __future__ import annotations

from .base import StateConfig
from .with_captcha import KA, RJ, UP
from .without_captcha import GA, HP, JH, UK

STATE_REGISTRY: dict[str, StateConfig] = {
    "UP": UP,
    "RJ": RJ,
    "KA": KA,
    "UK": UK,
    "HP": HP,
    "GA": GA,
    "JH": JH,
}


def get_state(code: str) -> StateConfig:
    key = code.upper()
    if key not in STATE_REGISTRY:
        raise KeyError(
            f"Unknown state code: {code!r}. Known: {sorted(STATE_REGISTRY)}"
        )
    return STATE_REGISTRY[key]


def list_states() -> list[StateConfig]:
    return list(STATE_REGISTRY.values())


def list_states_by_captcha(requires_captcha: bool) -> list[StateConfig]:
    """Return configs whose ``requires_captcha`` flag matches the argument."""
    return [cfg for cfg in STATE_REGISTRY.values() if cfg.requires_captcha is requires_captcha]


__all__ = (
    "StateConfig",
    "STATE_REGISTRY",
    "get_state",
    "list_states",
    "list_states_by_captcha",
)
