"""Artifact writing option models."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Optional

from di_effect_compat.runtime.attrs import define

# ============================================================================
# Public API
# ============================================================================


@define(slots=True)
class JsonWriteOptions:
    """Canonical JSON write options for artifact runtime helpers."""

    indent: Optional[int] = 2
    ensure_ascii: bool = True
    sort_keys: bool = True
    default: Optional[Callable[[Any], Any]] = None
    encoding: str = 'utf-8'
    newline: Optional[str] = '\n'
    mode: str = 'w'
    ensure_parent: bool = True
