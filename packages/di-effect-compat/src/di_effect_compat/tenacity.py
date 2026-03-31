"""Tenacity compatibility wrapper for retry helpers.

Responsibility: Centralize tenacity imports behind the compat boundary.
Usage: Import retry helpers from here instead of importing tenacity directly.
Boundary: No retry policy or orchestration logic.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from typing import Any
from typing import Tuple

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AsyncRetrying',
    'Retrying',
    'retry_if_exception_type',
    'stop_after_attempt',
    'wait_exponential',
    'wait_fixed',
]

# ============================================================================
# Private Helpers
# ============================================================================


def _load_tenacity_exports() -> Tuple[Any, Any, Any, Any, Any, Any]:
    """Return tenacity public exports or raise one explicit ImportError."""
    try:
        module = import_module('tenacity')
    except ImportError as exc:
        raise ImportError('tenacity is required for retry features') from exc
    return (
        module.AsyncRetrying,
        module.Retrying,
        module.retry_if_exception_type,
        module.stop_after_attempt,
        module.wait_exponential,
        module.wait_fixed,
    )


# ============================================================================
# Module State
# ============================================================================

(
    AsyncRetrying,
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
    wait_fixed,
) = _load_tenacity_exports()
