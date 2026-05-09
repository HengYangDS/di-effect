"""Control-plane transport env owner.

Responsibility: define the single lowest-level owner surface for control-plane transport env tokens.
Usage: import from process/runtime modules that need canonical control-plane env names or raw env values.
Boundary: transport tokens plus raw env reads only; authority semantics live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

# ============================================================================
# Types and Constants
# ============================================================================

GOVERNANCE_FACTS_MANIFEST_ENV = 'DI_EFFECT_GOVERNANCE_FACTS_MANIFEST'
ACTIVE_SKILL_MANIFEST_ENV = 'DI_EFFECT_ACTIVE_SKILL_MANIFEST'
ACTIVE_SKILL_NAMES_ENV = 'DI_EFFECT_ACTIVE_SKILL_NAMES'
ACTIVE_SKILL_OBLIGATIONS_ENV = 'DI_EFFECT_ACTIVE_SKILL_OBLIGATIONS'
CHANGED_SCOPE_AUTHORITY_ENV = 'DI_EFFECT_CHANGED_SCOPE_AUTHORITY'
POLICY_SCOPED_TARGETS_ENV = 'DI_EFFECT_POLICY_SCOPED_TARGETS'
GOVERNANCE_FACTS_CHANGED_SCOPE_AUTHORITY = 'governance_facts'

# ============================================================================
# Public API
# ============================================================================


def governance_facts_manifest_value(
    env: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the normalized governance-facts manifest env value."""
    env_mapping = os.environ if env is None else env
    return _normalized_token(env_mapping.get(GOVERNANCE_FACTS_MANIFEST_ENV, ''))


def active_skill_manifest_value(
    env: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the normalized active-skill manifest env value."""
    env_mapping = os.environ if env is None else env
    return _normalized_token(env_mapping.get(ACTIVE_SKILL_MANIFEST_ENV, ''))


def active_skill_names(
    env: Optional[Mapping[str, str]] = None,
) -> Tuple[str, ...]:
    """Return the active-skill names as ordered normalized tokens."""
    env_mapping = os.environ if env is None else env
    return tuple(
        token.strip()
        for token in _normalized_token(env_mapping.get(ACTIVE_SKILL_NAMES_ENV, '')).split(',')
        if token.strip()
    )


def active_skill_obligations(
    env: Optional[Mapping[str, object]] = None,
) -> Dict[str, Tuple[str, ...]]:
    """Return active-skill obligations parsed from one canonical JSON env payload."""
    env_mapping = os.environ if env is None else env
    return _normalized_obligations(env_mapping.get(ACTIVE_SKILL_OBLIGATIONS_ENV, ''))


def changed_scope_authority_value(
    env: Optional[Mapping[str, str]] = None,
) -> str:
    """Return the normalized changed-scope authority env value."""
    env_mapping = os.environ if env is None else env
    return _normalized_token(env_mapping.get(CHANGED_SCOPE_AUTHORITY_ENV, ''))


def encode_policy_scoped_target_paths(paths: Sequence[object]) -> str:
    """Return a JSON env payload for active policy scoped-target files."""
    return json.dumps(_normalized_text_tuple(list(paths)), sort_keys=True)


def policy_scoped_target_paths(
    env: Optional[Mapping[str, object]] = None,
) -> Tuple[str, ...]:
    """Return active policy scoped-target file paths from the env payload."""
    env_mapping = os.environ if env is None else env
    return _normalized_json_text_tuple(env_mapping.get(POLICY_SCOPED_TARGETS_ENV, ''))


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_token(value: object) -> str:
    return str(value or '').strip()


def _normalized_obligations(value: object) -> Dict[str, Tuple[str, ...]]:
    raw_mapping = _decoded_mapping(value)
    if raw_mapping is None:
        return {}
    return {
        normalized_key: _normalized_text_tuple(raw_values)
        for key, raw_values in raw_mapping.items()
        for normalized_key in (str(key or '').strip(),)
        if normalized_key
    }


def _decoded_mapping(value: object) -> Optional[Mapping[str, object]]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    token = _normalized_token(value)
    if not token:
        return None
    try:
        payload = json.loads(token)
    except ValueError:
        return None
    if not isinstance(payload, Mapping):
        return None
    payload_mapping = cast(Mapping[object, object], payload)
    return {str(key): value for key, value in payload_mapping.items()}


def _normalized_json_text_tuple(value: object) -> Tuple[str, ...]:
    if isinstance(value, list):
        return _normalized_text_tuple(value)
    token = _normalized_token(value)
    if not token:
        return ()
    try:
        payload = json.loads(token)
    except ValueError:
        return ()
    if not isinstance(payload, list):
        return ()
    return _normalized_text_tuple(payload)


def _normalized_text_tuple(values: object) -> Tuple[str, ...]:
    if not isinstance(values, list):
        return ()
    return tuple(token for token in (_normalized_token(value) for value in values) if token)
