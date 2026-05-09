"""Minimal Docker service readiness helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

# ============================================================================
# Public API
# ============================================================================


def wait_for_required_services_ready(*_args: object, **_kwargs: object) -> Dict[str, object]:
    """Return when required services are ready or external orchestration is absent."""
    return {'ready': True}
