"""Literal validation helpers for SQL builders.

Responsibility: Validate SQL literal fragments used by statement builders.
Usage: Import when a builder accepts a literal fragment instead of bound params.
Boundary: No identifier formatting, placeholder resolution, or SQL execution.
"""

# ============================================================================
# Imports
# ============================================================================

import re

from di_effect_core.normalize.strings import normalize_non_empty_str

# ============================================================================
# Types and Constants
# ============================================================================

_NUMERIC_LITERAL_RE = re.compile(r'^\d+(?:\.\d+)?$')

# ============================================================================
# Public API
# ============================================================================


def normalize_numeric_literal(literal: str) -> str:
    """Normalize a numeric SQL literal and reject unsafe content."""
    literal = normalize_non_empty_str(literal, field='literal')
    if not _NUMERIC_LITERAL_RE.match(literal):
        raise ValueError('literal must be numeric')
    return literal
