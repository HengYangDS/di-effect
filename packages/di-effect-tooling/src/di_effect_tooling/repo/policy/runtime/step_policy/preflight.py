"""Repo-policy runtime preflight contract.

Responsibility: define cache-hit semantics attached to one policy step identity.
Usage: import from policy registry and focused preflight tests.
Boundary: preflight contract only; registry declarations live in registry.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

_PreflightCacheChecker = Callable[[Path, dict, Dict[str, str]], bool]

# ============================================================================
# Public API
# ============================================================================


@frozen
class PolicyRuntimePreflightPolicy:
    """Declared preflight cache semantics for one policy step identity."""

    checker: Optional[_PreflightCacheChecker] = None
    messages: Tuple[str, ...] = ()
    success_outcome: str = 'preflight_cache_hit'
