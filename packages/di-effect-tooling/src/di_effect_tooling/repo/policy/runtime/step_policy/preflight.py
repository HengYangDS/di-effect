"""Repo-policy runtime preflight contract.

Responsibility: define cache-hit semantics attached to one policy step identity.
Usage: import from policy registry and focused preflight tests.
Boundary: preflight contract only; registry declarations live in registry.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_PreflightCacheChecker = Callable[[Path, dict, dict[str, str]], bool]

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyRuntimePreflightPolicy:
    """Declared preflight cache semantics for one policy step identity."""

    checker: _PreflightCacheChecker | None = None
    messages: tuple[str, ...] = ()
    success_outcome: str = 'preflight_cache_hit'
