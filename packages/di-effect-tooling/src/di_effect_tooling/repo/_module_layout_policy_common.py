"""Private shared helpers for module-layout policy modules.

Responsibility: hold small normalization helpers shared by module-layout policy modules.
Usage: imported only by sibling repo tooling modules.
Boundary: pure normalization helpers; no filesystem access or policy file IO.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _context_spec(policy: dict, context: str) -> Optional[dict]:
    """Return one normalized context spec.

    Args:
        policy (dict): Loaded module-layout policy payload.
        context (str): Context name to resolve.

    Returns:
        Optional[dict]: Matching context spec when present, else `None`.
    """
    contexts = policy.get('contexts')
    if not isinstance(contexts, dict):
        return None
    spec = contexts.get(context)
    return spec if isinstance(spec, dict) else None


def _string_tuple(raw: object) -> Tuple[str, ...]:
    """Return a normalized tuple of non-empty strings.

    Args:
        raw (object): Candidate list payload.

    Returns:
        Tuple[str, ...]: Stable string tuple with empty values removed.
    """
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


def _as_limit(raw: object) -> int:
    """Return one normalized non-negative integer limit.

    Args:
        raw (object): Candidate numeric payload.

    Returns:
        int: Positive integer limit, or `0` when unset or invalid.
    """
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


def _as_level(raw: object) -> Optional[str]:
    """Return one normalized issue level token.

    Args:
        raw (object): Candidate issue level payload.

    Returns:
        Optional[str]: Normalized lowercase issue level, or `None`.
    """
    if not isinstance(raw, str):
        return None
    token = raw.strip().lower()
    return token or None


def _as_definition_docstrings(raw: object) -> Optional[str]:
    """Return one normalized definition-docstring policy token.

    Args:
        raw (object): Candidate definition-docstring policy payload.

    Returns:
        Optional[str]: Normalized policy token, or `None` when unset/invalid.
    """
    if not isinstance(raw, str):
        return None
    token = raw.strip().lower()
    if token in {'all', 'public-only', 'none'}:
        return token
    return None
