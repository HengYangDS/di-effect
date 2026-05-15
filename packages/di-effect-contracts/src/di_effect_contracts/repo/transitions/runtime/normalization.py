"""Transition runtime normalization helpers.

Responsibility: normalize transition runtime tokens, modes, statuses, and transition contract
mapping inputs.
Usage: import from transition runtime contract builders before value construction.
Boundary: normalization only; no runtime planning, proof execution, IO, or Chronicle writing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Tuple

from di_effect_compat.runtime.map_backend import MapBackend
from di_effect_compat.runtime.map_backend import map_backend
from di_effect_contracts.repo.transitions.contract.build import build_transition_contract_id
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_patch,
)
from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_tokens,
)

from .fields import DEFAULT_PLAN_MODE
from .fields import TRANSITION_RUN_MODES
from .fields import TRANSITION_RUNTIME_STATUSES

# ============================================================================
# Public API
# ============================================================================


def normalize_transition_runtime_tokens(value: object) -> Tuple[str, ...]:
    """Return de-duplicated transition runtime tokens."""
    return tuple(normalize_transition_contract_tokens(value))


def normalize_transition_runtime_text(value: object) -> str:
    """Return one stripped transition runtime text value."""
    return str(value or '').strip()


def normalize_transition_runtime_mode(value: object) -> str:
    """Return one normalized transition run mode."""
    mode = normalize_transition_runtime_text(value).lower() or DEFAULT_PLAN_MODE
    if mode not in TRANSITION_RUN_MODES:
        message = 'unsupported transition run mode: {}'.format(mode)
        raise ValueError(message)
    return mode


def normalize_transition_runtime_status(value: object, *, default: str) -> str:
    """Return one normalized transition runtime status."""
    status = normalize_transition_runtime_text(value).lower() or default
    if status not in TRANSITION_RUNTIME_STATUSES:
        message = 'unsupported transition runtime status: {}'.format(status)
        raise ValueError(message)
    return status


def normalize_transition_contract_map(value: object) -> MapBackend:
    """Return one normalized transition-contract map backend."""
    to_dict = getattr(value, 'to_dict', None)
    if callable(to_dict):
        value = to_dict()
    if not isinstance(value, Mapping):
        value = {}
    return map_backend(normalize_transition_contract_patch(value))


def transition_contract_id(transition_contract: Mapping[str, object]) -> str:
    """Return the stable transition id for one normalized transition contract."""
    explicit_id = normalize_transition_runtime_text(transition_contract.get('id'))
    if explicit_id:
        return explicit_id
    return build_transition_contract_id(
        transition_contract.get('stage'),
        transition_contract.get('subject_ids'),
    )
