"""Workflow execution identifier normalization.

Responsibility: normalize user-facing workflow run identifiers.
Usage: import from workflow execution runtimes and tests.
Boundary: pure string normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

import re

# ============================================================================
# Public API
# ============================================================================


def normalize_execution_id(
    value: object,
    *,
    default: str,
    replace_with: str = '_',
) -> str:
    """Normalize one execution id into a filesystem- and CLI-safe token."""
    fallback = str(default or '').strip() or 'run'
    replacement = str(replace_with or '_')
    raw = str(value or '').strip() or fallback
    normalized = re.sub(r'[^A-Za-z0-9_.-]+', replacement, raw).strip(replacement)
    return normalized or fallback
