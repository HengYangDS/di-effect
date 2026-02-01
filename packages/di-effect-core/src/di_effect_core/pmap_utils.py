"""Pyrsistent pmap helpers."""

from typing import Mapping
from typing import Optional

from pyrsistent import pmap
from pyrsistent.typing import PMap

__all__ = [
    'to_pmap',
]


def to_pmap(value: Optional[Mapping[str, object]]) -> PMap[str, object]:
    """Convert an optional mapping into a pyrsistent map."""
    if not value:
        return pmap()
    return pmap(value)
