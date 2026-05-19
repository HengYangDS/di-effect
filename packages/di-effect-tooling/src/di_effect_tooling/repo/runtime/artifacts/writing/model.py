"""Artifact writing option models."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from typing import Any

from di_effect_foundation.runtime.attrs import define

# ============================================================================
# Public API
# ============================================================================


@define(slots=True)
class JsonWriteOptions:
    """Canonical JSON write options for artifact runtime helpers."""

    indent: int | None = 2
    ensure_ascii: bool = True
    sort_keys: bool = True
    default: Callable[[Any], Any] | None = None
    encoding: str = 'utf-8'
    newline: str | None = '\n'
    mode: str = 'w'
    ensure_parent: bool = True
