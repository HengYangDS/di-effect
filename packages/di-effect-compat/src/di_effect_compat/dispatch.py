"""Dispatch compatibility helpers (Python 3.6-3.13)."""

try:
    from functools import singledispatchmethod
except ImportError:
    from singledispatchmethod import singledispatchmethod

__all__ = [
    'singledispatchmethod',
]
