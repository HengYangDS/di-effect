"""Shared runtime identifier normalization helpers.

Responsibility: Keep shared runtime identifiers consistent across publication and reporting surfaces.
Usage: Import from repo runtimes that need stable shell-safe identifier tokens.
Boundary: pure string normalization only; no filesystem, provider, or CLI coupling.
"""

# ============================================================================
# Public API
# ============================================================================


def normalize_execution_id(
    raw: object,
    *,
    default: str,
    replace_with: str = '_',
) -> str:
    """Return one shell-safe execution identifier token."""
    cleaned = []
    for char in str(raw or ''):
        if char.isalnum() or char in ('-', '_'):
            cleaned.append(char)
        else:
            cleaned.append(replace_with)
    token = ''.join(cleaned).strip('-_')
    return token or str(default).strip() or 'run'
