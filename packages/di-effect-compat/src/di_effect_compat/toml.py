"""TOML loading compatibility helpers.

Responsibility: Provide a stable TOML loader across versions.
Usage: Use when parsing TOML content from files or strings.
Boundary: No file IO or config policy.
"""

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    import tomllib
except ImportError:
    import tomli as tomllib

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'tomllib',
]
