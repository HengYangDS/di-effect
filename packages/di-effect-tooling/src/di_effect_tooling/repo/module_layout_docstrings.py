"""Definition-docstring policy helpers for module-layout governance.

Responsibility: expose schema-driven definition-docstring requirements by context.
Usage: imported by module-layout checks that need context-specific docstring enforcement.
Boundary: pure helpers over an already-loaded policy payload; no implicit policy file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo._module_layout_policy_common import _as_definition_docstrings
from di_effect_tooling.repo._module_layout_policy_common import _context_spec

# ============================================================================
# Exports
# ============================================================================

__all__ = ['context_definition_docstrings']

# ============================================================================
# Public API
# ============================================================================


def context_definition_docstrings(policy: dict, context: str) -> str:
    """Return the definition-docstring policy for one context.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        str: One of ``all``, ``public-only``, or ``none``.
    """
    spec = _context_spec(policy, context)
    if spec is not None:
        token = _as_definition_docstrings(spec.get('definition_docstrings'))
        if token is not None:
            return token
    if context == 'library':
        return 'public-only'
    if context in {'test', 'scenario_suite', 'other'}:
        return 'none'
    return 'all'
