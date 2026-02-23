"""TOML loading compatibility helpers.

Responsibility: Provide a stable TOML loader so config parsing stays portable.
Usage: Use when parsing TOML content from files or strings.
Boundary: No file IO or config policy.
"""

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    import tomllib
except ImportError:
    try:
        import tomli as tomllib  # type: ignore[no-redef]
    except ImportError as exc:
        raise ImportError('tomli is required on Python < 3.11') from exc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'tomllib',
]
