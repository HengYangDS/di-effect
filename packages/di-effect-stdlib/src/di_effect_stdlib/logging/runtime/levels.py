"""Logging level helpers for the stdlib logging package.

Responsibility: Normalize textual logging levels to stdlib numeric values.
Usage: Import from logging configuration and output helpers.
Boundary: Level translation only; process identity lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import logging as stdlib_logging

# ============================================================================
# Public API
# ============================================================================


def level_to_int(level: str) -> int:
    """Convert a string level name to its numeric logging value."""
    return getattr(stdlib_logging, level.upper(), stdlib_logging.INFO)
