"""Shared example IO manager wiring.

Responsibility: build example IO managers from declarative registration steps.
Usage: call ``build_io_manager(...)`` from example IO modules with connector registrations.
Boundary: manager construction only; connector behavior stays in example or package registrars.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable

from di_effect_data.io.runtime.manager import IOManager

# ============================================================================
# Public API
# ============================================================================


def build_io_manager(*registrars: Callable[[IOManager], object]) -> IOManager:
    """Return an IO manager after applying each registration step in order."""
    manager = IOManager()
    for registrar in registrars:
        registrar(manager)
    return manager
