"""State registry.

To add a new state:
  1. Create scripts/ias_land_tracker/states/<state_name>.py exporting a StateConfig.
  2. Import it below and add it to STATE_REGISTRY.
That's the entire change. No other module needs editing.
"""

from .base import StateConfig
from .uttar_pradesh import UP
from .rajasthan import RJ
from .karnataka import KA


STATE_REGISTRY: dict[str, StateConfig] = {
    "UP": UP,
    "RJ": RJ,
    "KA": KA,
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
