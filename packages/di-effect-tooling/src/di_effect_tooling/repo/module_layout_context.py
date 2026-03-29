"""Module-layout context helpers.

Responsibility: expose schema-driven context metadata for module-layout governance.
Usage: import from checks and normalizers that need section names or thresholds by context.
Boundary: pure helpers over an already-loaded policy payload; no implicit policy file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from di_effect_tooling.repo._module_layout_policy_common import _as_level
from di_effect_tooling.repo._module_layout_policy_common import _as_limit
from di_effect_tooling.repo._module_layout_policy_common import _context_spec
from di_effect_tooling.repo._module_layout_policy_common import _string_tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'context_allowed_top_level_calls',
    'context_helpers_private_only',
    'context_size_limits',
    'context_size_levels',
    'context_split_trigger_level',
    'context_split_trigger_limits',
    'helper_section_for_context',
    'promote_context_for_main_guard',
]

# ============================================================================
# Public API
# ============================================================================


def helper_section_for_context(policy: dict, context: str) -> Optional[str]:
    """Return the canonical helpers section name for one context.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        Optional[str]: Canonical helper section name, or `None`.
    """
    spec = _context_spec(policy, context)
    if spec is None:
        return None
    value = spec.get('helper_section')
    if not isinstance(value, str):
        return None
    token = value.strip()
    return token or None


def context_helpers_private_only(policy: dict, context: str) -> bool:
    """Return whether helpers in one context must remain private-only.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        bool: `True` when helpers must remain private-only.
    """
    spec = _context_spec(policy, context)
    return bool(spec and spec.get('helpers_private_only', False))


def context_size_limits(policy: dict, context: str) -> Tuple[int, int]:
    """Return soft and hard size thresholds for one context.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        Tuple[int, int]: Soft and hard size thresholds for the context.
    """
    spec = _context_spec(policy, context)
    if spec is None:
        return 0, 0
    size_limits = spec.get('size_limits')
    if not isinstance(size_limits, dict):
        return 0, 0
    return _as_limit(size_limits.get('soft')), _as_limit(size_limits.get('hard'))


def context_size_levels(policy: dict, context: str) -> Tuple[Optional[str], Optional[str]]:
    """Return enforcement levels for soft and hard size thresholds.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        Tuple[Optional[str], Optional[str]]: Soft and hard enforcement levels.
    """
    spec = _context_spec(policy, context)
    if spec is None:
        return None, None
    size_limits = spec.get('size_limits')
    if not isinstance(size_limits, dict):
        return None, None
    return _as_level(size_limits.get('soft_level')), _as_level(size_limits.get('hard_level'))


def context_split_trigger_limits(policy: dict, context: str) -> Tuple[int, int, int]:
    """Return split-trigger thresholds for one context.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        Tuple[int, int, int]: Export, public-class, and public-function thresholds.
    """
    spec = _context_spec(policy, context)
    if spec is None:
        return 0, 0, 0
    split_triggers = spec.get('split_triggers')
    if not isinstance(split_triggers, dict):
        return 0, 0, 0
    return (
        _as_limit(split_triggers.get('max_exports')),
        _as_limit(split_triggers.get('max_public_classes')),
        _as_limit(split_triggers.get('max_public_functions')),
    )


def context_split_trigger_level(policy: dict, context: str) -> Optional[str]:
    """Return the enforcement level for split triggers.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        Optional[str]: Split-trigger enforcement level, or `None`.
    """
    spec = _context_spec(policy, context)
    if spec is None:
        return None
    split_triggers = spec.get('split_triggers')
    if not isinstance(split_triggers, dict):
        return None
    return _as_level(split_triggers.get('level'))


def context_allowed_top_level_calls(policy: dict, context: str) -> Tuple[str, ...]:
    """Return context-wide top-level call exceptions.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        Tuple[str, ...]: Allowed top-level call names for the context.
    """
    spec = _context_spec(policy, context)
    if spec is None:
        return ()
    return _string_tuple(spec.get('allowed_top_level_calls'))


def promote_context_for_main_guard(policy: dict, context: str) -> Optional[str]:
    """Return the promoted context when a main guard is present.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        Optional[str]: Promoted context name, or `None`.
    """
    spec = _context_spec(policy, context)
    if spec is None:
        return None
    value = spec.get('promote_to_context_on_main_guard')
    if not isinstance(value, str):
        return None
    token = value.strip()
    return token or None
