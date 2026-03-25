"""Tenacity compatibility wrapper for retry helpers.

Responsibility: Centralize tenacity imports behind the compat boundary.
Usage: Import retry helpers from here instead of importing tenacity directly.
Boundary: No retry policy or orchestration logic.
"""

# ============================================================================
# Imports
# ============================================================================

import importlib
from typing import Any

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


def _load_tenacity() -> Any:
    """Import the tenacity module or raise an explicit ImportError.

    Returns:
        Any: Imported tenacity module.

    Raises:
        ImportError: If tenacity is not installed.
    """
    try:
        return importlib.import_module('tenacity')
    except ImportError as exc:
        raise ImportError('tenacity is required for retry features') from exc


# ============================================================================
# Module State
# ============================================================================

_tenacity = _load_tenacity()

AsyncRetrying = _tenacity.AsyncRetrying
Retrying = _tenacity.Retrying
retry_if_exception_type = _tenacity.retry_if_exception_type
stop_after_attempt = _tenacity.stop_after_attempt
wait_exponential = _tenacity.wait_exponential
wait_fixed = _tenacity.wait_fixed
