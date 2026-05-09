"""Singledispatch compatibility helpers.

Responsibility: Provide singledispatch support so dispatch stays version-safe.
Usage: Use when dispatching behavior by runtime type.
Boundary: No dispatch registry policy.
"""

# ============================================================================
# Imports
# ============================================================================

import functools

from di_effect_compat.typing.dynamic import as_dynamic

# ============================================================================
# Public API
# ============================================================================

try:
    if not hasattr(functools, 'singledispatchmethod'):
        raise AttributeError('functools.singledispatchmethod is unavailable')
    singledispatchmethod = functools.singledispatchmethod
except (AttributeError, ImportError):  # pragma: no cover - Python < 3.8
    try:
        _backport_dispatch = as_dynamic(__import__('singledispatchmethod'))
    except ImportError as exc:
        raise ImportError('singledispatchmethod is required on Python < 3.8') from exc
    singledispatchmethod = _backport_dispatch.singledispatchmethod
