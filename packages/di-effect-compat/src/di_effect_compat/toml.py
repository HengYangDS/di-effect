"""TOML compatibility helpers (Python 3.6-3.13)."""

try:
    import tomllib
except ImportError:
    import tomli as tomllib

__all__ = [
    'tomllib',
]
