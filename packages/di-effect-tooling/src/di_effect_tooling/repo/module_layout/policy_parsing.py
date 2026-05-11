"""Module-layout policy parsing helpers.

Responsibility: hold small normalization helpers shared by module-layout policy modules.
Usage: imported by module-layout policy consumers within the repo tooling domain.
Boundary: pure normalization helpers; no filesystem access or policy file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


def context_spec(policy: dict, context: str) -> Optional[dict]:
    """Return one normalized context spec."""
    contexts = policy.get('contexts')
    if not isinstance(contexts, dict):
        return None
    spec = contexts.get(context)
    if not isinstance(spec, dict):
        return None
    return _resolve_context_spec(policy, spec)


def contract_spec(policy: dict, raw: object) -> Optional[dict]:
    """Return one normalized contract spec."""
    return _resolve_contract_spec(policy, raw, seen=())


def string_tuple(raw: object) -> Tuple[str, ...]:
    """Return a normalized tuple of non-empty strings."""
    if not isinstance(raw, list):
        return ()
    values = []
    for item in raw:
        if not isinstance(item, str):
            continue
        token = item.strip().replace('\\', '/')
        if token:
            values.append(token)
    return tuple(values)


def as_limit(raw: object) -> int:
    """Return one normalized non-negative integer limit."""
    if isinstance(raw, bool):
        return 0
    if isinstance(raw, int):
        value = raw
    elif isinstance(raw, str):
        try:
            value = int(raw.strip())
        except ValueError:
            return 0
    else:
        return 0
    return value if value > 0 else 0


def as_level(raw: object) -> Optional[str]:
    """Return one normalized issue level token."""
    if not isinstance(raw, str):
        return None
    token = raw.strip().lower()
    return token or None


def as_definition_docstrings(raw: object) -> Optional[str]:
    """Return one normalized definition-docstring policy token."""
    if not isinstance(raw, str):
        return None
    token = raw.strip().lower()
    if token in {'all', 'public-only', 'none'}:
        return token
    return None


# ============================================================================
# Private Helpers
# ============================================================================


def _context_preset_spec(policy: dict, name: str) -> Optional[dict]:
    presets = policy.get('context_presets')
    if not isinstance(presets, dict):
        return None
    spec = presets.get(name)
    return spec if isinstance(spec, dict) else None


def _resolve_context_spec(policy: dict, spec: dict, *, seen: Tuple[str, ...] = ()) -> dict:
    resolved: Dict[str, object] = {}
    preset_name = spec.get('preset')
    if isinstance(preset_name, str):
        token = preset_name.strip()
        if token and token not in seen:
            preset = _context_preset_spec(policy, token)
            if preset is not None:
                resolved.update(_resolve_context_spec(policy, preset, seen=(*seen, token)))
    for key, value in spec.items():
        if key == 'preset':
            continue
        if key in {'size_limits', 'split_triggers'}:
            resolved[key] = _merge_mapping(resolved.get(key), value)
            continue
        if key == 'contract':
            base_contract = contract_spec(policy, resolved.get(key))
            override_contract = contract_spec(policy, value)
            resolved[key] = _merge_mapping(base_contract, override_contract)
            continue
        resolved[key] = value
    return dict(resolved)


def _resolve_contract_spec(policy: dict, raw: object, *, seen: Tuple[str, ...]) -> Optional[dict]:
    if isinstance(raw, str):
        token = raw.strip()
        if not token or token in seen:
            return None
        contracts = policy.get('contracts')
        if not isinstance(contracts, dict):
            return None
        candidate = contracts.get(token)
        if not isinstance(candidate, dict):
            return None
        return _resolve_contract_spec(policy, candidate, seen=(*seen, token))
    if not isinstance(raw, dict):
        return None
    resolved: Dict[str, object] = {}
    raw_mapping = mapping_or_empty(raw)
    ref = raw_mapping.get('ref')
    if isinstance(ref, str):
        base = _resolve_contract_spec(policy, ref, seen=seen)
        if isinstance(base, dict):
            resolved.update(mapping_or_empty(base))
    for key, value in raw_mapping.items():
        if key == 'ref':
            continue
        resolved[key] = value
    return dict(resolved) if resolved else None


def _merge_mapping(base: object, override: object) -> Dict[str, object]:
    merged: Dict[str, object] = {}
    if isinstance(base, dict):
        merged.update(mapping_or_empty(base))
    if isinstance(override, dict):
        merged.update(mapping_or_empty(override))
    return merged
