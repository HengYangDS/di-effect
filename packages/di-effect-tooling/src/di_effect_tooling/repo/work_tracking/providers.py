"""Work-tracking provider defaults.

Responsibility: Define canonical provider selection defaults for work-tracking workflows.
Usage: Import provider helpers from run/check scripts instead of repeating fallback rules.
Boundary: Pure value logic; no filesystem, process, or network access.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Set

from .policy import WORK_TRACKING_ADAPTER_ONLY_PROVIDERS
from .policy import WORK_TRACKING_ALLOWED_PROVIDERS
from .policy import single_master_provider

# ============================================================================
# Public API
# ============================================================================


def default_master_provider() -> str:
    """Return canonical default source provider for single-master workflows."""
    return _normalized_token(single_master_provider())


def default_adapter_provider(source_provider: str = '', *, exclude: Iterable[str] = ()) -> str:
    """Return preferred adapter-side provider for projection/reconcile workflows."""
    source = _normalized_token(source_provider) or default_master_provider()
    excluded = {source, 'control_plane'}
    excluded.update(token for token in map(_normalized_token, exclude) if token)
    provider = _first_available_provider(WORK_TRACKING_ADAPTER_ONLY_PROVIDERS, excluded=excluded)
    if provider:
        return provider
    provider = _first_available_provider(WORK_TRACKING_ALLOWED_PROVIDERS, excluded=excluded)
    return provider or source


# ============================================================================
# Private Helpers
# ============================================================================


def _normalized_token(value: object) -> str:
    return str(value or '').strip().lower()


def _first_available_provider(candidates: Iterable[str], *, excluded: Set[str]) -> str:
    for item in candidates:
        token = _normalized_token(item)
        if token and token not in excluded:
            return token
    return ''
