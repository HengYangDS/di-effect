"""Importlib.metadata compatibility helpers (Python 3.6-3.13)."""

try:
    from importlib import metadata
    from importlib.metadata import PackageNotFoundError
    from importlib.metadata import entry_points as _entry_points
    from inspect import signature

    if not signature(_entry_points).parameters:
        raise ImportError('entry_points lacks parameter support')

    entry_points = _entry_points
except (ImportError, AttributeError, ValueError, TypeError):
    import importlib_metadata as metadata
    from importlib_metadata import PackageNotFoundError
    from importlib_metadata import entry_points


__all__ = [
    'metadata',
    'entry_points',
    'PackageNotFoundError',
]
